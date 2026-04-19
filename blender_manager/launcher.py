"""Launch a Blender executable detached from this process."""

import os
import subprocess


def launch(executable: str) -> None:
    """
    Start Blender as a fully detached process so closing the manager
    does not terminate Blender (and vice versa).
    """
    subprocess.Popen(
        [executable],
        start_new_session=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
