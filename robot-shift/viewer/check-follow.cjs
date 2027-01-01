// Compare the offline viewer with the raw logs, never its own computed totals.
const path = require("node:path");
const fs = require("node:fs");
const assert = require("node:assert/strict");
const { read, launch } = require("./common.cjs");
const src = path.resolve(__dirname, "../results/follow");
const raw = JSON.parse(read(path.join(src, "summary.json")));
const plan = JSON.parse(read(path.join(src, "plan.json")));
const pageText = read(path.resolve(__dirname, "../media/follow.html"));
const trials = read(path.join(src, "trials.jsonl"))
  .trim()
  .split("\n")
  .map((t) => JSON.parse(t));
const screens = process.argv.includes("--screens");
const dest = path.resolve(__dirname, "../work");
async function main() {
  const browser = await launch();
  try {
    const p = await browser.newPage({ offline: true, viewport: { width: 1280, height: 890 } });
    p.setDefaultTimeout(12000);
    let errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    p.on("request", (r) => errors.push(r.url().substring(0, 60)));
    await p.setContent(pageText);
    assert.deepEqual(errors, []);
    const archive = await p.evaluate(() => JSON.parse(document.getElementById("archive").textContent));
    const { featured, groups } = archive;
    const [ix, side] = featured;
    const shot = async (tag) => {
      if (screens) {
        fs.mkdirSync(dest, { recursive: true });
        await p.screenshot({
          path: path.join(dest, "follow-" + tag + ".jpg"),
          type: "jpeg",
          quality: 90,
          fullPage: true,
        });
      }
    };
    assert.equal(archive.total, trials.length);
    let rowNo = 0;
    for (const [mode, seeds] of Object.entries(plan.sets)) {
      for (const [index, seed] of seeds.entries()) {
        const a = groups[mode][index];
        assert.equal(a.seed, seed);
        for (const [i, r] of a.runs.entries()) {
          const s = trials[rowNo++];
          assert.deepEqual(
            [mode, seed, plan.policies[Math.floor(i / 2)], Boolean(i % 2)],
            [s.mode, s.seed, s.control, s.flip],
          );
          assert.deepEqual(
            r.t.map((t) => t / 1000),
            s.return_s,
          );
          assert.deepEqual(
            r.m.map((t) => t / 1000),
            s.window_mm,
          );
          assert.equal(r.end / 1000, s.seconds);
          assert.equal(r.reason, s.reason);
        }
      }
    }
    assert.equal(rowNo, trials.length);
    const first = groups.shift[ix - 1].runs[side];
    assert.equal(first.reason, "window");
    assert.equal(await p.locator("#pair").inputValue(), String(ix - 1));
    assert.equal(await p.locator("#scrub").inputValue(), String(first.t.length + 1));
    assert.equal(await p.locator("#mm" + side).textContent(), (first.m.at(-1) / 1000).toFixed(3));
    assert.equal(await p.locator("#time" + side).textContent(), "× " + (first.end / 1000).toFixed(3));
    assert.equal(
      await p.locator("#sync").getAttribute("href"),
      "../media/late-roll.html#clip=3&t=" + (first.end / 1000).toFixed(3),
    );
    await shot("main");
    await p.locator("#how summary").click();
    const command = await p.locator("#command").textContent();
    assert.equal(
      command,
      "python -m rally.duel " +
        groups.shift[ix - 1].seed +
        " --mode shift" +
        (side ? " --flip" : "") +
        " --after roll",
    );
    for (const width of [1440, 1024, 880, 813, 768, 621, 600, 414, 390, 360, 320]) {
      await p.setViewportSize({ width, height: 885 });
      const fail = await p.evaluate(() => {
        const clipped = Array.from(
          document.querySelectorAll(
            "html,body,header,.intro,.row,.toolbar,.actions,.read,.time,.who,.cells,.board,.trip,.choices,.seek,.aside,code,.foot,.which,nav",
          ),
        )
          .filter((o) => o.clientWidth && o.scrollWidth > o.clientWidth + 1)
          .map((o) => [o.id || o.className || o.tagName, o.clientWidth, o.scrollWidth]);
        const span = Array.from(document.querySelectorAll(".cells")).map((o) => o.getBoundingClientRect());
        const lines = span.map(
          (s) => Math.abs(s.x - span[0].x) < 0.1 && Math.abs(s.width - span[0].width) < 0.1,
        );
        return { clipped, aligned: lines.every(Boolean) };
      });
      assert.deepEqual(fail, { clipped: [], aligned: true }, String(width) + " " + JSON.stringify(fail));
      if (width === 390 || width === 320) await shot(width);
      for (const step of [1, 23, 64]) {
        const xy = await p.locator("#cells1").evaluate((c, n) => {
          c.scrollIntoView({ block: "center" });
          const r = c.children[n - 1].getBoundingClientRect();
          return [r.left + r.width / 2, r.top + r.height / 2];
        }, step);
        await p.mouse.click(...xy);
        assert.equal(
          await p.locator("#scrub").inputValue(),
          String(step),
          "step " + step + " at width " + width,
        );
        const detail = await p.evaluate(() =>
          [...document.querySelectorAll(".read")].map((s) => s.textContent),
        );
        const ms =
          first.t[step - 1] ??
          (step === first.t.length + 1 ? first.end : groups.shift[ix - 1].runs[4 + side].t[step - 1]);
        assert.equal(
          await p.locator("#sync").getAttribute("href"),
          "../media/late-roll.html#clip=3&t=" + (ms / 1000).toFixed(3),
        );
        assert.deepEqual(
          detail,
          groups.shift[ix - 1].runs.map((r) =>
            r.m.length < step ? "—" : (r.m[step - 1] / 1000).toFixed(3),
          ),
        );
      }
      await p.locator("#featured").click();
    }
    await p.setViewportSize({ width: 1250, height: 890 });
    await p.locator("#how summary").click();
    await p.locator("#scrub").press("Home");
    assert.equal(await p.locator("#scrub").inputValue(), "1");
    await p.locator("#ahead").click();
    assert.equal(await p.locator("#scrub").inputValue(), "2");
    await p.locator("#back").click();
    assert.equal(await p.locator("#scrub").inputValue(), "1");
    for (const mode of ["stress", "shift"]) {
      await p.locator('[data-mode="' + mode + '"]').click();
      for (const mm of [0, 5, 10]) {
        await p.locator('[data-mm="' + mm + '"]').click();
        const rows = await p.evaluate(() =>
          [...document.querySelectorAll("#bars .row")].map((o) => [
            +o.dataset.both,
            +o.dataset.gains,
            +o.dataset.losses,
          ]),
        );
        const study = raw.groups[mode];
        for (const [k, key] of plan.policies.entries()) {
          const cp = k ? study.versus_player[key].find((x) => x.min_mm === mm) : { gained: 0, lost: 0 };
          assert.deepEqual(rows[k], [study.controls[key].both_at_least_mm[String(mm)], cp.gained, cp.lost]);
        }
        for (const vs of ["serve", "roll", "follow"]) {
          const k = plan.policies.indexOf(vs);
          await p.locator('[data-policy="' + vs + '"]').click();
          assert.equal(await p.locator('[data-policy="' + vs + '"]').getAttribute("aria-pressed"), "true");
          const diff = study.versus_player[vs].find((x) => x.min_mm === mm);
          const numbers = {
            gain: diff.gained,
            loss: diff.lost,
            miss: diff.neither,
            both: diff.both_pass,
            any: plan.sets[mode].length,
          };
          for (const [filter, n] of Object.entries(numbers)) {
            assert.equal(await p.locator('#filter option[value="' + filter + '"]').isDisabled(), n === 0);
            if (n === 0) continue;
            await p.selectOption("#filter", filter);
            const list = await p.evaluate(() =>
              [...document.getElementById("pair").options].map((o) => +o.value),
            );
            const target = groups[mode]
              .map((p, i) => {
                const pass = (index) =>
                  p.runs
                    .slice(index, index + 2)
                    .every((r) => r.t.length === plan.goal && Math.min(...r.m) >= mm * 1000);
                const state = pass(0) ? (pass(2 * k) ? "both" : "loss") : pass(2 * k) ? "gain" : "miss";
                return state === filter || filter === "any" ? i : -1;
              })
              .filter((i) => i >= 0);
            assert.deepEqual(list, target);
            assert.equal(list.length, n);
            await p.selectOption("#pair", String(list.at(-1)));
            await p.locator("#next").click();
            assert.equal(await p.locator("#pair").inputValue(), String(list[0]));
            await p.locator("#prev").click();
            assert.equal(await p.locator("#seed").textContent(), "seed " + plan.sets[mode][list.at(-1)]);
            if (mode === "shift" && filter === "loss" && mm === 0) await shot("loss");
          }
        }
      }
    }
    assert.deepEqual(errors, []);
    console.log(
      "Matched " +
        rowNo +
        " full traces, all conditions, gains, losses, four filters, both winds, 11 widths and offline navigation.",
    );
  } finally {
    await browser.close();
  }
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
