# Daily run, 6:30 AM New York time

Alexey asked on December 25, 2026 for six pairs a day, chosen by Claude. DATE below is today's date in New York (`TZ=America/New_York date +%F`).

1. Start from a fresh `git pull` of `main`. If `days/DATE.json` exists, the day is done: stop.
2. `python3 daily/draw.py /tmp/DATE` draws about 130 candidates and writes `sheet_nasa.jpg`, `sheet_micro.jpg` and `candidates.json`. Needs ImageMagick and Pillow. Look at both sheets. Draw again into another folder if there are not six strong pairs.
3. Choose six pairs. Look for a real echo of form first, then texture, then colour. Avoid people, spacecraft, hardware, collages, maps, text, dates burned into the picture and measurement overlays. Use at least three microscope archives, and vary the day: do not make every pair a sphere. Skip a picture that is close to one shown in the last week.
4. Write `/tmp/DATE/picks.json` (format in `build.py`). Captions: a short title saying what it is, then one or two plain sentences, only facts in the archive's record or read off the label's scale bar. Say so when the archive does not say what something is. Fix a credit only to match the record.
5. Look at each microscope picture at full size and set `crop` to cut its label. Usual bottoms: Cell Image Library pollen 0.935, CDC 0.862, NFFA 0.825. Some have none.
6. `python3 daily/build.py /tmp/DATE DATE`. It refuses repeats, missing credits and small pictures.
7. `node daily/check.js PLAYWRIGHT OUTDIR`, then look at the desktop screenshots. Fix what fails.
8. Commit "Add DATE" and push to `main`. Vercel updates by itself. Check that https://bigandsmall.vercel.app/days.js contains DATE.
9. Reply in one short message naming the pairs, or in one line what failed. Never change who can see the repository, and never spend money.

If an archive is down, use the others. If the run cannot finish, leave `main` as it was: the site keeps showing the last day.
