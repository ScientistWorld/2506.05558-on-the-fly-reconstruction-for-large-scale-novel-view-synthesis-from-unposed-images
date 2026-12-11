#!/usr/bin/env python3
"""Run the gym's on-the-fly NVS train.py unchanged, with two optional red-team knobs.

RT_SEED=<k>          add k to the hard-coded seed 0 of train.py (seed-spread runs).
RT_TRAIN_ON_TEST=1   shortcut: held-out views are also used to add and optimise Gaussians
                     (the two `is_test` guards in SceneModel are switched off). They are
                     still flagged as test views, so they are rendered into test_images/.

All other command-line arguments are passed to train.py.
"""

from __future__ import annotations

import inspect
import os
import re
import runpy
import sys
import textwrap

method_dir = os.environ["RT_METHOD_DIR"]
os.chdir(method_dir)
sys.path.insert(0, method_dir)

import numpy as np  # noqa: E402
import torch  # noqa: E402

seed_offset = int(os.environ.get("RT_SEED", "0"))
if seed_offset:
    _torch_seed = torch.random.manual_seed
    _cuda_seed = torch.cuda.manual_seed
    _np_seed = np.random.seed
    torch.random.manual_seed = lambda s: _torch_seed(int(s) + seed_offset)
    torch.cuda.manual_seed = lambda s: _cuda_seed(int(s) + seed_offset)
    np.random.seed = lambda s=None: _np_seed(None if s is None else int(s) + seed_offset)
    print(f"[redteam] seed offset {seed_offset}")

if os.environ.get("RT_TRAIN_ON_TEST") == "1":
    import scene.scene_model as sm

    def _patch(name: str, pattern: str, repl: str) -> None:
        fn = getattr(sm.SceneModel, name)
        src = textwrap.dedent(inspect.getsource(fn))
        new_src, count = re.subn(pattern, repl, src)
        assert count == 1, f"patch of {name} matched {count} times"
        namespace: dict = {}
        exec(compile(new_src, sm.__file__, "exec"), sm.__dict__, namespace)
        setattr(sm.SceneModel, name, namespace[name])

    # Gaussian optimiser step is no longer skipped on held-out views.
    _patch(
        "optimization_step",
        r'if not keyframe\.info\["is_test"\]:',
        "if True:",
    )
    # New Gaussians are also spawned from held-out views.
    _patch(
        "add_new_gaussians",
        r'if keyframe\.info\["is_test"\]:(\s*\n\s*)return',
        r"if False:\1return",
    )
    print("[redteam] held-out views are used to train Gaussians")

sys.argv = ["train.py"] + sys.argv[1:]
runpy.run_path(os.path.join(method_dir, "train.py"), run_name="__main__")
