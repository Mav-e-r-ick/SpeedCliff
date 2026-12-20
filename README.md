# SpeedCliff

**Fix the village entry before the first crash.**
Road Safety Hackathon 2027, CoERS IIT Madras. Theme 01: Safer Speeds on Rural Roads and Highways.

Live app: https://mav-e-r-ick.github.io/SpeedCliff/app/ · Demo video: `ADD LINK` · Pitch deck: `ADD LINK`

## The problem

When a village road is upgraded, drivers can go faster, but the village and the school stay where they are.
Two-wheeler riders, walkers and children are hit at the point where the open road becomes a village street.
Crash maps cannot warn about these places until crashes are recorded there.

- 70.8% of India's 2024 road deaths were in rural areas (MoRTH, *Road Accidents in India 2024*).
- PMGSY-III requires a road safety audit only for roads **longer than 5 km** (Programme Guidelines, cl. 8.2(i)).
- In the government's own records, **1,263 of 7,263 upgraded roads** are 5 km or shorter. They carry **1,841** of the places we marked, 408 of them at schools.

## What it does

1. **Find.** Lists every place where an upgraded road gives a driver open road and then meets a village or school. 16,537 places in 16 states.
2. **Visit.** Six yes/no questions at the roadside. Wrong flags are recorded too.
3. **Speed.** Measures vehicle speeds from a phone video, automatically or by hand. The video stays on the phone.
4. **Sheet.** One page for the Junior Engineer: what is missing, quantities from IRC:99-2018, and cost from editable rates.
5. **Proof.** How often the map was right, how accurate the phone was, and whether speeds fell after the fix, each with its uncertainty.

## How it works

**Screening** (`screening/screen.py`). Each road is sampled every 10 m. Speed is capped at 50 km/h, the design speed for village roads on plains (NRIDA), and lower on bends. Within 150 m of a village of 250 or more people, or 100 m of a school, the cap drops to 25 km/h. That is the IRC:99-2018 value for National and State Highways passing through villages (Table 4.1); the code gives no figure for village roads, so we borrow it as a safety target. It is not a legal limit. A place is marked only if a driver can hold 45 km/h for at least 100 m just before it.

**Speed** (`app/speedcore.js`). Four marks on the road give a perspective map from picture to metres. NanoDet finds vehicles, a small tracker follows them, and a robust line fit gives speed. A correction removes the bias caused by seeing both the near and far side of a vehicle.

## Run it

No installation. Serve the `app` folder:

```
cd app
python3 -m http.server 8000
```

Open http://localhost:8000. To put it on your phone, push this repository to GitHub and turn on Pages for it, then open `…/app/`. After the first visit it also works without signal.

Re-create the data (Python 3, `pip install numpy scipy pyshp xlrd`): download the `Proposals`, `Habitation` and `Facilities` zips for each state and `MasterData.xls` from the DataMeet mirror, name them as the header of `screen.py` says, then run `python screening/screen.py DATA_DIR app/data`.

Tests: `node tests/geometry.test.js`. App test: see `tests/run_app_test.py`.

## Results so far, including failures

| Check | Result | What it does and does not show |
| --- | --- | --- |
| Are marked villages real settlements? | 31.9% of 13,553 marked villages have a separately GPS-surveyed facility within 150 m, against 8.8% of 13,478 control stretches on the same roads: **3.6 times** as many | The marks point at lived-in places. It is not a hit rate. Both layers come from the same ministry programme, so part of this agreement is built in. Only visits can settle it |
| Speed maths, simulated cameras, 300 runs each | Good set-up: half within 1.3%, 95% within 4.1% | Geometry and tracking work. No real detector in this test |
| Same, phone turned 5° | 95% within 8% | Usable, so stand square to the road |
| Same, phone turned 25° | 95% within 23% only | **Fails.** In the same simulation the app refused every set-up turned 10° or more |
| Same, marks 8 px off | 95% within 22% only | **Fails.** Place marks with the magnifier |
| Same, tape wrong by 5% | Speeds about 6% high | Measure with a tape |
| Drawn clip with known speeds (button in the app) | 35.7, 51.5 and 45.6 km/h read for true 36, 54 and 45: all within 5% | The whole tool, detector included, on an easy scene. Run it on your own phone |
| Real street clip, 8 vehicles (USA, daylight) | 8 of 8 found, no false ones. 7 within 6.0% of frame-by-frame hand timing, reading slow by 3.4% on average; 1 was 13% off where the video is corrupted | Small test. Timing only, since road distance was unknown. Hand timing is itself good to about 5% |
| Two-wheelers, autos, tractors, Indian village roads | **Not tested yet** | Use the by-hand mode and report what the automatic tool misses |
| Night, rain, fog | **Not tested. Expect failure** | Daylight use only for now |
| Places visited / speeds measured in the field | Not recorded yet | |

## Known limits

- The road list is a March 2022 snapshot. Check that the upgrade is finished.
- Villages are single points, not outlines. Some marks will be wrong.
- "No audit required" is the programme rule. A state may still have done one.
- We have not shown that upgrading roads raises speeds or crashes. Studies elsewhere are mixed. That is what before-and-after measurement is for.
- A fall in speed is not proof of lives saved.

## Who runs it after a pilot

State rural road agencies, at design and at handover, with the district road safety committee. Needs: one phone, one tape, one trained engineer or student, and half a day per road. It adds to CoERS's DDHI and Sanjaya work, which starts from recorded crashes.

## Team

| Name | Role |
| --- | --- |
| `ADD` | `ADD` |

See `CREDITS.md` for every dataset, model and library.
