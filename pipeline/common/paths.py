"""Finding the project folder on any computer and on Google Colab.

The one place that knows about Google Colab and Google Drive folders, so no script holds a personal path.
"""

import os
import sys
from pathlib import Path

ROOT_VARIABLE = "PIPELINE_PROJECT_ROOT"
DRIVE_MOUNT = "/content/drive"


def _is_project(folder):
    return (Path(folder) / "pipeline" / "settings").is_dir()


def _on_colab():
    return "google.colab" in sys.modules


def _root_from_this_file():
    here = Path(__file__).resolve()
    for folder in here.parents:
        if (folder / "pipeline").is_dir():
            return folder
    raise RuntimeError(
        "Project folder not found: no folder above %s holds 'pipeline/'." % here
    )


def _root_on_colab():
    how_to_set = (
        "Set it in the first cell of the notebook, for example: "
        "import os; os.environ['%s'] = '<the folder that holds pipeline/>'"
        % ROOT_VARIABLE
    )
    named = os.environ.get(ROOT_VARIABLE, "").strip()
    if named:
        if not _is_project(named):
            raise RuntimeError(
                "%s is set to '%s', but that folder does not hold 'pipeline/settings/'. %s"
                % (ROOT_VARIABLE, named, how_to_set)
            )
        return Path(named)
    if not os.path.isdir(DRIVE_MOUNT):
        raise RuntimeError(
            "Project folder not found: %s is not set and Google Drive is not mounted at %s. "
            "Mount Drive, or name the folder. %s"
            % (ROOT_VARIABLE, DRIVE_MOUNT, how_to_set)
        )
    found = []
    for folder, subfolders, _files in os.walk(DRIVE_MOUNT):
        if _is_project(folder):
            found.append(Path(folder))
            subfolders[:] = []
        else:
            subfolders[:] = sorted(
                name for name in subfolders if not name.startswith(".")
            )
    if len(found) == 1:
        return found[0]
    if not found:
        raise RuntimeError(
            "Project folder not found: no folder under %s holds 'pipeline/settings/'. %s"
            % (DRIVE_MOUNT, how_to_set)
        )
    raise RuntimeError(
        "More than one project folder found under %s: %s. Name the one to use. %s"
        % (DRIVE_MOUNT, ", ".join(str(folder) for folder in found), how_to_set)
    )


def project_root():
    """Return the project folder (the folder that holds 'pipeline/') as a Path.

    On a computer: the folder above this file that holds 'pipeline/'.
    On Google Colab: the folder named in the environment variable PIPELINE_PROJECT_ROOT, and if that is
    not set, the one folder on the mounted Drive that holds 'pipeline/settings/'. Drive is not mounted here.
    """
    if _on_colab():
        return _root_on_colab()
    return _root_from_this_file()
