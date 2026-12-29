"""The *_core modules have no ROS imports: these tests run on any machine with pytest."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "metamove_bridge"))
