# Credits and licences

| What | Where used | Source and licence |
| --- | --- | --- |
| PMGSY Rural Connectivity Datasets, Ministry of Rural Development, 2022 | `app/data/` (derived) | https://geosadak-pmgsy.nic.in/opendata/ through https://github.com/datameet/pmgsy-geosadak. Government Open Data Licence – India |
| NanoDet detector (`object_detection_nanodet_2022nov.onnx`) | `app/model/nanodet.json` (same weights, stored as base64 text) | OpenCV Zoo, https://github.com/opencv/opencv_zoo. Apache-2.0 |
| ONNX Runtime Web 1.20.1 | `app/model/ort*` | Microsoft, https://github.com/microsoft/onnxruntime. MIT |
| Known-speed clip | `app/model/practice.mp4` | Drawn by `tests/make_practice_clip.py`. MIT |
| Street clip used in one test (not included) | `tests/real_video_check.csv` | https://github.com/ahmetozlu/vehicle_counting_tensorflow |
| Overpass typeface | loaded from Google Fonts | SIL Open Font Licence |
| Idea of comparing approach speed with the speed a place needs | `screening/` | Established work: New Zealand curve-risk model, https://esri.com/about/newsroom/?p=56152 ; CurveFinder, University of Wisconsin |
| Code and analysis | all | Written with the help of Claude, an AI assistant, and checked by the team |
