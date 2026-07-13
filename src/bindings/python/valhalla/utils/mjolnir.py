"""Valhalla tile building utilities.

Provides in-process tile building via the C++ mjolnir pipeline, so OSM PBF
files can be turned into routing tiles without shelling out to
`valhalla_build_tiles`.
"""

import json
import tempfile
from pathlib import Path
from typing import List, Optional, Tuple, Union

try:
    from ._mjolnir import BuildStage, build_tile_set as _build_tile_set
except ModuleNotFoundError:
    from _mjolnir import BuildStage, build_tile_set as _build_tile_set  # type: ignore[no-redef]

__all__ = ["TileBuilder", "BuildStage"]


def _coerce_config(config: Union[Path, str, dict]) -> Tuple[str, Optional[str]]:
    """Coerce a config to a file path string.

    Accepts Path, str (file path or JSON), or dict.  Returns ``(path, temp_file)``
    where *temp_file* is the path of a temporary file that must live as long as
    the config is needed (``None`` when no temp file was created).

    Unlike ``parse_and_validate_config`` this does **not** verify that tile data
    already exists on disk — the output ``tile_dir`` may not exist yet.
    """
    if isinstance(config, dict):
        with tempfile.NamedTemporaryFile(
            "w", suffix=".json", prefix="valhalla_build_config_", delete=False
        ) as f:
            json.dump(config, f)
            return (f.name, f.name)
    elif isinstance(config, str):
        if Path(config).is_file():
            return (config, None)
        stripped = config.strip()
        if stripped.startswith(("{", "[")):
            json.loads(config)  # validate
            return (config, None)
        raise FileNotFoundError(
            f"Valhalla JSON config file doesn't exist: {config}"
        )
    elif isinstance(config, Path):
        if not config.is_file():
            raise FileNotFoundError(
                f"Valhalla JSON config file doesn't exist: {config}"
            )
        return (str(config.resolve()), None)
    else:
        raise TypeError(f"Valhalla JSON config can't be of type {type(config)}")


# Re-export BuildStage unchanged so it lives at the mjolnir module level.
BuildStage = BuildStage


class TileBuilder:
    """Build Valhalla routing tiles from OSM PBF files.

    Configuration can be provided as a ``Path``, a JSON string, or a ``dict``.
    The config must contain a ``mjolnir`` section with at minimum ``tile_dir``
    (the directory where output tiles will be written).

    Example::

        from valhalla.utils.mjolnir import TileBuilder

        config = {
            "mjolnir": {
                "tile_dir": "/tmp/valhalla_tiles",
                "concurrency": 4,
                "logging": {"type": "std_out"},
            },
        }
        builder = TileBuilder(config)
        builder.build(["extract.osm.pbf"])
    """

    def __init__(self, config: Union[Path, str, dict]):
        """Initialise TileBuilder with Valhalla configuration.

        :param config: Valhalla config as Path, JSON string, or dict.
            Must contain a valid ``mjolnir`` section with ``tile_dir``.
        :raises TypeError: When *config* type is not one of the accepted types.
        :raises FileNotFoundError: When a file path does not exist.
        :raises json.JSONDecodeError: When a JSON string is invalid.
        :raises ValueError: When ``mjolnir.tile_dir`` is missing.
        """
        config_path, temp_file_path = _coerce_config(config)
        self._config_path = config_path
        self._temp_file_path = temp_file_path

        if Path(config_path).is_file():
            with open(config_path) as f:
                config_dict = json.load(f)
        else:
            config_dict = json.loads(config_path)

        mjolnir = config_dict.get("mjolnir", {})
        if not mjolnir.get("tile_dir"):
            raise ValueError(
                "Config is missing required 'mjolnir.tile_dir' setting. "
                "This specifies where output tiles will be written."
            )

    def build(
        self,
        input_files: List[str],
        start_stage: BuildStage = BuildStage.INITIALIZE,
        end_stage: BuildStage = BuildStage.CLEANUP,
    ) -> bool:
        """Build Valhalla routing tiles.

        :param input_files: List of paths to OSM PBF files.
        :param start_stage: Pipeline stage to start at (default: INITIALIZE).
        :param end_stage: Pipeline stage to end at (default: CLEANUP).
        :returns: True on success.
        :raises RuntimeError: If tile building fails.
        """
        return _build_tile_set(
            self._config_path, input_files, start_stage, end_stage
        )
