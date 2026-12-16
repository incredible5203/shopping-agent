"""Apply the D30 revision with positive monetary role validation."""
from pathlib import Path
import runpy


def patch(src):
    return runpy.run_path(str(Path(__file__).with_name('review.py')))['patch'](src,positive=True)
