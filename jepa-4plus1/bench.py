"""Run the upstream scoring function with optional, auditable perturbations."""
import math
import xml.etree.ElementTree as ET
from types import SimpleNamespace
from unittest.mock import patch

import mujoco as mj
import numpy as np
from sim import env, eval as grader
from sim.policy import Policy
from baseline.copula import Policy as Copula

TASKS = env.TASKS
PUSH = TASKS[1]


def setup(policy, task, seed, word, shift=0):
    """Upstream start() with controller selection and the optional upstream XY shift."""
    xml, bases, goals = env.scene(task, seed, word)
    deltas = []
    if shift:
        root = ET.fromstring(xml)
        rng = np.random.default_rng([seed, 0x53484946])
        for body in root.findall('./worldbody/body'):
            if body.find('freejoint') is None:
                continue
            angle = rng.uniform(-math.pi, math.pi)
            delta = shift * np.array([np.cos(angle), np.sin(angle)])
            pos = np.fromstring(body.get('pos'), sep=' ')
            pos[:2] += delta / 1000
            body.set('pos', env.vec(pos))
            deltas.append(delta.tolist())
        xml = ET.tostring(root, encoding='unicode')
    m = mj.MjModel.from_xml_string(xml)
    d = mj.MjData(m)
    agent = policy(task, bases, goals)
    d.qpos[:16].reshape(2, 8)[:, :6] = agent.home
    d.qpos[:16].reshape(2, 8)[:, 6:] = [0.035, -0.035]
    mj.mj_forward(m, d)
    return (m, d, agent), deltas


def run(task, seed, policy=Policy, *, shift=0, force=1, reverse=False,
        observe=None, word='JEPA'):
    """Only perturb the layout before compilation and the external push on onset.

    The original evaluator decides which letter to disturb and when to turn the
    force on and off. No scoring condition or termination check is replaced.
    The optional trace reader sees the live state before each physics step.
    """
    if task != PUSH and (force != 1 or reverse):
        raise ValueError("force changes apply only to the push task")
    rig, deltas = setup(policy, task, seed, word, shift)
    m, d, agent = rig
    info = {}
    if shift:
        info['shifts_mm'] = deltas
    step_index = 0
    events = []

    def step(model, data):
        nonlocal step_index
        if agent.phase in ('sweep', 'via', 'drag', 'flip', 'recover') and agent.phase not in events:
            events.append(agent.phase)
        if task == PUSH and not info.get('force_N'):
            # The evaluator writes one force and leaves it set for 55 steps.
            keys = np.flatnonzero(data.xfrc_applied[19:19+len(agent.g), 1])
            if len(keys):
                assert len(keys) == 1
                idx = 19 + keys[0]
                applied = data.xfrc_applied[idx, :2]
                applied *= force
                if reverse:
                    applied[1] *= -1
                info.update(force_N=applied.copy().tolist(),
                            origin_mm=(data.xpos[idx]*1000).tolist(),
                            impulse_tick=step_index, item=int(keys[0]))
        if observe is not None:
            observe(step_index, model, data, agent)
        mj.mj_step(model, data)
        step_index += 1

    # Each worker is a single-threaded process. Redirect only scene creation
    # and the one physics step for this call, restoring both names on exit.
    with patch.object(grader, 'start', lambda *a: rig), \
         patch.object(grader, 'mj', SimpleNamespace(mj_step=step)):
        record = grader.trial((task, seed, word))
    info['moves'] = events
    if 'item' in info:
        info['final_mm'] = (d.xpos[19+info['item']]*1000).tolist()
    return record | info
