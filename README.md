# Big and Small

A project by [Alexey Yurenev](https://yurenev.com).

Six pairs of pictures a day. Each sets a NASA photograph beside a picture made through a microscope. Pictures are drawn at random from open archives, then matched by an AI, Claude.

- `index.html` is the whole page. It reads `days.js` and `img/`, and needs no build step.
- `days/` holds one file per day. `daily/build.py` checks them and writes `days.js`.
- `daily/` holds the scripts, and `daily/DAILY.md` the steps of the daily run. Vercel does not serve this folder.

Sources and licences are listed on the Info page, and every picture carries its own credit.
