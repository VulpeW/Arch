const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');

const deadline = Date.parse('2026-11-18T23:05:00+08:00');
const logFile = path.join(__dirname, 'odds-observations.jsonl');

function record(event) {
  fs.appendFileSync(logFile, JSON.stringify({ observedAt: new Date().toISOString(), ...event }) + '\n');
}

async function observeRace(browser, race) {
  await new Promise(resolve => setTimeout(resolve, (race - 1) * 4000));
  const url = 'https://bet.hkjc.com/en/racing/wp/2026-11-18/HV/' + race;
  const page = await browser.newPage();
  await page.route(/\.(?:png|jpg|jpeg|gif|webp|woff2?)(?:\?|$)/i, route => route.abort());
  let previous;
  let heartbeat = 0;

  try {
    while (Date.now() < deadline) {
      try {
        if (page.url() === 'about:blank' || !previous) {
          await page.goto(url, { waitUntil: 'commit', timeout: 30000 });
        }
        const runners = page.locator('tr.rc-odds-row').filter({ has: page.locator('td[id^=horseName_]') });
        await runners.first().waitFor({ state: 'attached', timeout: 30000 });
        const horses = await page.evaluate(() => Array.from(document.querySelectorAll('tr.rc-odds-row'))
          .filter(row => row.querySelector('td[id^="horseName_"]'))
          .map(row => {
            const read = prefix => row.querySelector('[id^="' + prefix + '"]')?.textContent.trim() ?? '';
            return { number: read('runnerNo_'), horse: read('horseName_'), jockey: read('jockey_'),
              trainer: read('trainer_'), win: read('odds_WIN_'), place: read('odds_PLA_') };
          }));
        if (!horses.length) throw new Error('Runner rows unavailable');
        const body = await page.locator('body').innerText();
        const displayedUpdate = body.match(/Last Update:\s*([^\n]+)/i)?.[1] ?? null;
        const status = body.split('\n').filter(line => /selling closed|betting closed|race result|final odds|current odds|race in progress/i.test(line));
        const snapshot = { horses, status };
        const key = JSON.stringify(snapshot);
        if (key !== previous || Date.now() - heartbeat >= 60000) {
          record({ race, url, displayedUpdate, kind: key !== previous ? 'change' : 'heartbeat', ...snapshot });
          previous = key;
          heartbeat = Date.now();
        }
        await page.waitForTimeout(2000);
      } catch (error) {
        previous = undefined;
        record({ race, kind: 'error', message: error.message });
        await new Promise(resolve => setTimeout(resolve, 10000));
      }
    }
  } finally {
    await page.close();
  }
}

async function main() {
  record({ kind: 'start', deadline: new Date(deadline).toISOString() });
  const browser = await chromium.launch({ channel: 'msedge' });
  try {
    // Races 1-4 are complete and already have dense observations in the log.
    // Keep the live run focused on the remaining races to avoid overloading
    // HKJC's JavaScript application with nine concurrent browser pages.
    await Promise.all([5, 6, 7, 8, 9].map(race => observeRace(browser, race)));
    record({ kind: 'complete' });
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  record({ kind: 'fatal', message: error.message });
  process.exitCode = 1;
});







