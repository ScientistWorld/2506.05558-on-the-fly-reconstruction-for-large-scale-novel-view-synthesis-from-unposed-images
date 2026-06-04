dependencies = ['torch']
from modules.xfeat import XFeat as _XFeat
import os
from pathlib import Path
import torch

def _workspace_root():
    return Path(__file__).resolve().parents[4]

def _xfeat_weights_path():
    env_path = os.environ.get("XFEAT_WEIGHTS")
    if env_path:
        return Path(env_path)
    return _workspace_root() / "data" / "downloads" / "models" / "xfeat.pt"

def XFeat(pretrained=True, top_k=4096, detection_threshold=0.05):
    """
    XFeat model
    pretrained (bool): kwargs, load pretrained weights into the model
    """
    weights = None
    if pretrained:
        local_weights = _xfeat_weights_path()
        if not local_weights.exists():
            raise FileNotFoundError(
                f"Missing XFeat weights at {local_weights}. "
                "Run scripts/download.sh on an internet-enabled node first."
            )
        weights = torch.load(local_weights, map_location="cpu")
    
    model = _XFeat(weights, top_k=top_k, detection_threshold=detection_threshold)
    return model
