# Sources and licences

The two-arm setup, Cartesian inverse kinematics and actuator interface in [piper.py](piper.py) adapt [Copula Lab's intact-zero-hl at 220c9d7](https://github.com/copula-lab/intact-zero-hl/tree/220c9d79ebeed0d71e7586128f36a83a58465a45) under the [MIT licence](LICENSE). Robot Shift adds four tasks, sensors, scoring rules, controllers and paired studies. This is an independent simulation project.

The PiPER MJCF [source](assets/piper.xml) and simplified [visual meshes](viewer/meshes.json) originate from the [AgileX PiPER model in MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/3b78155ed197a4dd19a744dafb7a1144631165bf/agilex_piper) © 2024 RosenYin, distributed under the [MIT licence](assets/LICENSE). This project extracts the kinematic tree, inertial parameters and actuators at runtime, replacing meshes with simplified contact geometry. Meshes reduced and quantized for the earlier JEPA 4+1 viewer are reused for illustration only.

The offline viewer adapts shared rendering utilities from the companion JEPA 4+1 project. It embeds [Three.js r188](https://github.com/mrdoob/three.js/tree/r188), its geometry helpers and all three licence notices. Build-time dependencies are listed in [viewer/package.json](viewer/package.json). MuJoCo and NumPy are installed separately.

The 88-second Robot Shift film uses the simulated poses and sensor images recorded by this project. Sound generated an original instrumental score and two sound-effects takes for the film. The final edit aligns the effects with simulation events. The 34-second portrait edit uses the closing 34 seconds of the same score, with a separate effects mix timed to its own replay data. Only the mixed soundtracks are included. No audio or video was captured from physical hardware.

## Borrowed Light / 借光

Borrowed Light is an original animated short set in the fictional Twin Swallow club. The club, players' identities, performances, payment device, weather, signage, lettering layouts, shot design and sound edit were made for this film. The underlying scored rallies come from this project's simulation. Scripted character actions are separate from the research results.

The 77 visual parts in [cinema/piper.npz](cinema/piper.npz) are derived from the [AgileX PiPER model](https://github.com/google-deepmind/mujoco_menagerie/tree/3b78155ed197a4dd19a744dafb7a1144631165bf/agilex_piper) © 2024 RosenYin under the [MIT licence](assets/LICENSE). See the [conversion script](cinema/mesh.py). The included display fonts are distributed under the SIL Open Font License 1.1. See [font sources and notices](cinema/fonts/README.md).

Original instrumental material, ambience and sound effects for the new film were generated with Sound. The feature combines material from 14 source takes. The short comparison has a separate effects edit. The listening pair consists of two excerpts of the film mix. Only mixed audio is included. The sound effects represent the events in the animation and are not recordings of real motors or balls.

Twelve Seconds (余光) uses the B take at its original speed in a new portrait set. Its effects edit reuses original Sound takes from Borrowed Light. The camera feeds on the two screens come from the simulator. The decorative cabinet, lamps, motor sounds and price of a game are fictional.

The after-hours interaction is a fictional encore. It reuses four original exposures of the locked shop and six brief effects excerpts from the finished film and comparison mixes. The timing is reproduced locally in the browser. No microphone input or learned behavior is involved.

## 这一拍 / One Return

The 80-second Mandarin companion uses the same physical simulation. It also shows two additional sets of replays and the two ungraded sensor feeds. [Breakdown notes](breakdown/README.md) link to the source for the shots, forecasts, score lights and checks against the experiments. Sound generated the original Mandarin speech with a fictional synthetic voice. The edit combines this narration with sound effects, atmosphere and original instrumental material from the film production. The audio in the release consists of the edited mixes. Private voice and recording data are excluded.

The [two-clock replay](media/delay.html) uses 81 fixed-camera reconstructions from the same simulation and 15 pairs of actual controller inputs. It reuses one short foley sample from the edited comparison. The lower diagram adds one post-hoc trial that stops updating the plan from camera data. It is excluded from all reported study counts.

## Production software

The CPU film renderer uses separately installed Embree, GLM, pybind11, OpenCV, Pillow, NumPy, SciPy, Open Image Denoise and FFmpeg. The neural denoiser processes the movie images only. It is independent of the ball tracking, control and scoring. See the [cinema build notes](cinema/README.md) and the [source map](docs/borrowed-light.md).
