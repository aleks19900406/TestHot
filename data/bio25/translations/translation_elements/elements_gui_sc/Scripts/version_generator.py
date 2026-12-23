import ctypes
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple, Type

from rde_c_tools.parser.utils import CtypesLEStruct
from rde_dev_tools.git import RepoManager, Version, VersionExporter


class ScSolutionVersion(CtypesLEStruct):
    _fields_ = [
        ("string", ctypes.c_char * 48),
        ("prerelease", ctypes.c_char * 12),
        ("buildmetadata", ctypes.c_char * 20),
        ("major", ctypes.c_uint8),
        ("minor", ctypes.c_uint8),
        ("patch", ctypes.c_uint8),
        ("is_dirty", ctypes.c_bool),
    ]


class CgiStudioVersion(CtypesLEStruct):
    _fields_ = [
        ("string", ctypes.c_char * 16),
        ("major", ctypes.c_uint8),
        ("minor", ctypes.c_uint8),
        ("patch", ctypes.c_uint8),
        ("tweak", ctypes.c_uint8),
    ]


class ScSolutionVersionExporter(VersionExporter):
    def export(self, version: Version) -> Tuple[VersionExporter.VersionFile, ...]:
        content = bytes(
            ScSolutionVersion(
                string=str(version).encode(),
                prerelease=version.prerelease.encode() if version.prerelease else b"",
                buildmetadata=version.buildmetadata.encode()
                if version.buildmetadata
                else b"",
                major=version.major,
                minor=version.minor,
                patch=version.patch,
                is_dirty=version.is_dirty,
            )
        )
        return (self.VersionFile(f"{self._file_meta}.bin", content),)


class VersionGetter:
    def __init__(self, repo: RepoManager, prefix: str) -> None:
        self._repo = repo
        self._prefix = self._decorate_prefix(prefix)

    def get(self) -> VersionExporter.VersionFile:
        ...

    @staticmethod
    def _decorate_prefix(name: str) -> str:
        prefix = "RawResource"
        if len(name) == 0:
            return prefix
        return f"{prefix}_{name}"


class DefaultVersionGetter(VersionGetter):
    def get(self) -> VersionExporter.VersionFile:
        return Version.from_index(self._repo).export(
            ScSolutionVersionExporter(VersionExporter.VersionFileMeta(self._prefix, ""))
        )[0]


class CgiStudioVersionGetter(VersionGetter):
    def get(self) -> VersionExporter.VersionFile:
        describe = self._repo._repo.git.describe("--long", "--dirty")
        numbers, *build_data = describe.split("-")
        *parts, tweak = numbers.split(".")
        version = Version.from_git_describe("-".join([".".join(parts), *build_data]))
        if version.buildmetadata or version.prerelease:
            raise RuntimeError("CGI Studio version must be clean!")
        content = CgiStudioVersion(
            string=f"{version.major}.{version.minor}.{version.patch}.{tweak}".encode(),
            major=version.major,
            minor=version.minor,
            patch=version.patch,
            tweak=int(tweak),
        )
        return VersionExporter.VersionFile(
            f"{VersionExporter.VersionFileMeta(self._prefix, '')}.bin", bytes(content)
        )


@dataclass
class RepoInfo:
    directory: str
    version_prefix: str
    version_getter: Type[VersionGetter]

    def __iter__(self):
        yield self.directory
        yield self.version_prefix
        yield self.version_getter


def main():
    solution_path = Path(__file__).parent.parent
    version_output_path = solution_path / "Solution" / "Resources" / "Versions"
    common_path = solution_path.parent.parent
    repo_infos = (
        RepoInfo("", "", DefaultVersionGetter),
        RepoInfo("src/Application", "SCHost", DefaultVersionGetter),
        RepoInfo("src/CgiStudio", "CGI", CgiStudioVersionGetter),
        RepoInfo("src/CgiAddons", "CGIA", DefaultVersionGetter),
        RepoInfo("src/SCSolution", "Assets", DefaultVersionGetter),
    )
    for repo_info in repo_infos:
        repo = RepoManager(common_path / repo_info.directory)
        version_file = repo_info.version_getter(repo, repo_info.version_prefix).get()
        version_file_path = version_output_path / version_file.name
        if version_file_path.exists():
            with version_file_path.open("rb") as f:
                if f.read() == version_file.content:
                    print(f"Skipping version {version_file_path.stem}")
                    continue
        with version_file_path.open("wb") as f:
            print(f"Exporting version {version_file_path.stem}")
            f.write(version_file.content)


if __name__ == "__main__":
    main()
