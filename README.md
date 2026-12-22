<div align="center">

# VLR Agent

**Draft Valorant agents like the pros.**

Pick a map and the agents your team already has. VLR Agent shows the agent pro teams most often picked next, based on 9,588 lineups from VCT 2023–2026.

<!-- Ganti dengan link Vercel setelah deploy -->
**[Open the live site](https://vlr-agent.vercel.app)** · [How it works](#how-it-works) · [Run it locally](#run-it-locally)

![VLR Agent draft screen on Lotus, recommending Neon after Omen and Sova](docs/preview.jpg)

</div>

## What it does

Valorant teams draft five agents for every map. VLR Agent answers one question during that draft: **given this map and the agents we already have, what did pro teams pick next?**

- **Ranked next picks.** The top 3 agents with how often pro teams picked each one in the same situation.
- **Reasons you can check.** For example "Your lineup has no Duelist yet", how many recent pro lineups share your picks, and the last pro match where it happened.
- **Complete the lineup.** Fills the remaining slots one pick at a time.
- **Shareable drafts.** The map and agents live in the URL, so a draft can be sent as a link.
- **All 13 maps,** including Summit, with maps outside the current pro pool marked "Off pool".

The percentage is how often pros made that pick. It is not a win rate.

## How it works

```
Kaggle VCT data  →  pipeline/ (Python)  →  web/public/model  →  web/ (Next.js, runs in the browser)
```

1. **Data.** Match data from every VCT 2023–2026 event, Kickoff to Champions: 55 tournaments, 9,588 five-agent lineups, 29 agents, 13 maps.
2. **Draft situations.** Each lineup is split into the 31 ways a team can know 0–4 of its agents. The agents still missing are the correct answers.
3. **Model.** A Random Forest over 46 features: the map, the agents already picked, how many are picked, and how many of each role. Recent games count more, since a game from 3 months ago carries half the weight of today's.
4. **Static export.** Scores for all 27,841 possible drafts on each map are computed ahead of time and stored as compressed files of about 460 KB per map. The website reads them in the browser, so it needs no server and answers instantly.

### Accuracy

Tested walk-forward on every VCT 2026 event: the model only learns from matches played before the event it is tested on (5,812 lineups in total).

| Method | Top pick right | Right pick in top 3 | Top 3, last slot only |
|---|---|---|---|
| Most picked agent on the map | 62.2% | 78.6% | 52.7% |
| Notebook model, never updated | 65.8% | 84.8% | 65.1% |
| Notebook model, retrained each event | 71.1% | 89.0% | 75.3% |
| **VLR Agent** | **74.0%** | **91.1%** | **80.1%** |

"Last slot only" is the hardest case: four agents are known and exactly one pick is correct.

## Built with

| Part | Tools |
|---|---|
| Model and data | Python, pandas, scikit-learn, pytest |
| Website | Next.js 16 (static export), React 19, TypeScript, Motion |
| Visuals | Canvas background that reacts to the cursor, Web Audio sound effects and an original ambient track (no audio files) |

## Project structure

```
├── pipeline/            Data checks, features, model, evaluation and export (python -m pipeline …)
├── tests/               13 pytest tests for the pipeline
├── web/                 The VLR Agent website (Next.js)
│   ├── app/             Pages: draft and "How it works"
│   ├── components/      Draft screen, header, background, sound
│   ├── lib/             Score decoding and pick reasons
│   ├── scripts/         HD image downloader (npm run images)
│   └── public/model/    Exported model files used by the site
├── hasil/               Research results, models and evaluation tables
├── 1_…4_*.ipynb         Research notebooks: data audit, EDA, features, modelling
├── app.py               First version of the recommender (Streamlit)
└── vct_2023 … vct_2026/ Raw VCT data
```

## Run it locally

**Website** (Node.js 20 or newer):

```bash
cd web
npm install
npm run images   # once: downloads HD agent and map art
npm run dev      # http://localhost:3000
```

**Pipeline** (Python 3.10 or newer):

```bash
pip install -r requirements.txt
python -m pipeline periksa    # check the raw data
python -m pytest tests        # run the tests
python -m pipeline evaluasi   # walk-forward evaluation per 2026 event
python -m pipeline ekspor     # write the model files for the website
```

**First version (Streamlit):** `streamlit run app.py`

## Updating the data

1. Download the latest version of the [Kaggle dataset](https://www.kaggle.com/datasets/ryanluong1/valorant-champion-tour-2021-2023-data) and replace the `vct_<year>` folders.
2. Add any new tournament to `pipeline/kalender.json`. Add a new map or agent to `MAP_BARU` or `AGENT_BARU` in `pipeline/data.py`.
3. Run `periksa`, the tests, `evaluasi` and `ekspor`, then `npm run images` for new art.
4. Commit and push. The site redeploys with the new data.

## Research background

The project started as a research study, in Indonesian, in the four notebooks. It compares baselines, Logistic Regression, Random Forest and MLP with an out-of-time split (train 2023–2025, test 2026). It also tests re-ranking by map win rate and role rules taken from the EDA, for example "every pro lineup has a Controller". The pipeline and website build on the Random Forest chosen there.

**Limits:** recommendations follow what pros pick. They do not take the enemy team, team style or patch changes into account. New agents such as Hush appear only after they have been played in VCT.

## Credits

- **Match data:** [Valorant Champion Tour 2021–2026 Data](https://www.kaggle.com/datasets/ryanluong1/valorant-champion-tour-2021-2023-data) by Ryan Luong on Kaggle.
- **Made by** Felix Benedictus Setiawan ([@CrowZF01](https://github.com/CrowZF01)), Informatics, Universitas Kristen Duta Wacana.

VLR Agent is not affiliated with VLR.gg. It was created under Riot Games' "Legal Jibber Jabber" policy using assets owned by Riot Games. Riot Games does not endorse or sponsor this project.
