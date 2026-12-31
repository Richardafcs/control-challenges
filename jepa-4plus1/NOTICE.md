### 来源及许可 / Attribution

This work builds on [Copula Lab's intact-zero-hl](https://github.com/copula-lab/intact-zero-hl/tree/220c9d79ebeed0d71e7586128f36a83a58465a45) (MIT, 2026). The simulator and evaluator in `sim/{env,eval,letters}.py`, two original evaluators in `eval/`, `requirements.txt`, and the reference in `baseline/copula.py` are copied unchanged. The submitted `sim/policy.py` is a derivative. See [LICENSE](LICENSE) and [AgileX PiPER license](assets/agilex_piper/LICENSE) for the respective notices. PiPER parameters come from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/main/agilex_piper).

The doubled-force and Y-reversal comparison follows [xbsheng's paired audit](https://github.com/xbsheng/heuristic-learning-robustness-audit/tree/243c261874610b4852f094581a49aaf317eeaf3e). This project independently instruments the test, proposes controller changes, and measures their effect.

## Visualisation

The simplified PiPER link meshes in `viewer/meshes.json` were derived from the [AgileX PiPER assets at MuJoCo Menagerie commit 3b78155](https://github.com/google-deepmind/mujoco_menagerie/tree/3b78155ed197a4dd19a744dafb7a1144631165bf/agilex_piper). The PiPER model is © 2024 RosenYin, distributed under the MIT license in `assets/agilex_piper/LICENSE`. Meshes are welded, reduced and quantized for illustration. They are absent from scored trials.

The self-contained 3D viewer includes [Three.js](https://github.com/mrdoob/three.js/tree/r188) and its geometry helpers. Its full license text, together with the simulator and robot licenses, appears in the disclosure at the bottom of the page. Optional build tools are listed in `viewer/package.json`. The smaller evaluation-only archive omits all viewer code and render assets.
