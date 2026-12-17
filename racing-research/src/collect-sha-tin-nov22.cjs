const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const { setTimeout: sleep } = require('node:timers/promises');

const meeting = '2026-11-22';
const postTimes = ['12:30', '13:00', '13:30', '14:15', '15:05', '15:35',
  '16:05', '16:40', '17:15', '17:50', '18:25'];
const races = postTimes.map((post, index) => ({
  number: index + 1,
  post: Date.parse(`${meeting}T${post}:00+08:00`),
}));
const deadline = Date.parse(`${meeting}T18:40:00+08:00`);
const probe = process.argv.includes('--probe');
const venue = 'ST';
const base = `https://bet.hkjc.com/en/racing/wp/${meeting}/${venue}/`;
const log = process.env.HKJC_LOG || path.join(__dirname, 'odds-2026-11-22-ST.jsonl');

function record(event) {
  const line = JSON.stringify({ observedAt: new Date().toISOString(), meeting, venue, ...event });
  if (probe) console.log(line);
  else fs.appendFileSync(log, line + '\n');
}

async function snapshot(page, race) {
  return page.evaluate(({ meeting, race }) => {
    const body = document.body.innerText;
    const date = meeting.split('-').reverse().join('/');
    const verified = body.split('\n').some(line => line.startsWith(date + ',') && /Sha Tin/i.test(line))
      && body.split('\n').some(line => line.trim() === 'Race ' + race);
    if (!verified) return null;
    const horses = Array.from(document.querySelectorAll('tr.rc-odds-row')).map(row => {
      const read = prefix => row.querySelector('[id^="' + prefix + '"]')?.textContent.trim() ?? '';
      return { number: read('runnerNo_'), horse: read('horseName_'), jockey: read('jockey_'),
        trainer: read('trainer_'), win: read('odds_WIN_'), place: read('odds_PLA_') };
    }).filter(horse => /^\d+$/.test(horse.number) && horse.horse);
    if (!horses.some(horse => /^\d+(\.\d+)?$/.test(horse.win))) return null;
    return { horses, displayedUpdate: body.match(/Last Update:[ \t]*([^\n]+)/i)?.[1]?.trim() ?? null };
  }, { meeting, race });
}

async function collect(page, race, until) {
  let lastKey, lastWrite = 0, lastLoad = 0, lastFeedChange = 0;
  let captured = false;
  while (Date.now() < until) {
    try {
      if (!lastLoad || Date.now() - Math.max(lastLoad, lastFeedChange) > 90000) {
        await page.goto(base + race.number, { waitUntil: 'commit', timeout: 12000 });
        lastLoad = Date.now();
        await page.locator('td[id^=horseName_]').first().waitFor({ state: 'attached', timeout: 18000 });
      }
      const data = await snapshot(page, race.number);
      if (!data && Date.now() - lastLoad < 35000) {
        await sleep(2000);
        continue;
      }
      if (!data) {
        const heading = (await page.locator('body').innerText({ timeout: 5000 }))
          .split('\n').filter(line => /Sha Tin|Happy Valley|^Race \d|Last Update/i.test(line)).slice(0, 5).join(' | ');
        throw new Error('Expected meeting, race or numerical odds unavailable: ' + heading);
      }
      const now = Date.now();
      const key = JSON.stringify(data);
      if (key !== lastKey) lastFeedChange = now;
      const approachingPost = now < race.post && race.post - now <= 30000;
      if (key !== lastKey || now - lastWrite >= 15000 || approachingPost || until - now <= 2200) {
        record({ race: race.number, kind: 'snapshot', scheduledPost: new Date(race.post).toISOString(),
          preScheduledPost: now < race.post, ...data });
        lastWrite = now;
      }
      lastKey = key;
      captured = true;
      if (probe) return true;
      await sleep(Math.min(2000, Math.max(0, until - Date.now())));
    } catch (error) {
      lastLoad = 0;
      record({ race: race.number, kind: 'error', message: error.message.split('\n')[0] });
      if (page.isClosed() || !page.context().browser()?.isConnected()) throw error;
      await sleep(5000);
    }
  }
  return captured;
}

async function run() {
  const end = probe ? Date.now() + 45000 : deadline;
  if (Date.now() >= end) throw new Error('Meeting capture window has ended');
  do {
    let browser;
    try {
      browser = await chromium.launch(process.env.HKJC_BROWSER_CHANNEL
        ? { channel: process.env.HKJC_BROWSER_CHANNEL } : {});
      const page = await browser.newPage();
      await page.route('**/*', route => ['image', 'font', 'media'].includes(route.request().resourceType())
        ? route.abort() : route.continue());
      if (probe) {
        if (!await collect(page, races[0], end)) throw new Error('Live odds probe did not return a verified snapshot');
        return;
      }
      record({ kind: 'start' });
      // R11 gets an early snapshot before R1 takes over the single browser tab.
      if (Date.now() < races[0].post - 300000) await collect(page, races.at(-1), Date.now() + 60000);
      for (const race of races) {
        const until = race.post + 120000;
        if (Date.now() < until) await collect(page, race, until);
      }
      record({ kind: 'complete' });
      return;
    } catch (error) {
      if (probe) throw error;
      record({ kind: 'browser-retry', message: error.message.split('\n')[0] });
      await sleep(10000);
    } finally {
      await browser?.close().catch(() => {});
    }
  } while (Date.now() < end);
  throw new Error('Capture window ended during recovery');
}

run().catch(error => {
  record({ kind: 'fatal', message: error.message });
  process.exitCode = 1;
});
