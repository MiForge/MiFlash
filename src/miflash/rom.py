import os
import shutil
import tarfile
from pathlib import Path

from rich.progress import Progress, BarColumn, DownloadColumn, TransferSpeedColumn, TimeRemainingColumn

from miflash.system import IS_TERMUX, console
from miflash.termux import ensure_shared_storage

ARCHIVE_EXTENSION = ".tgz"
IMAGES_FOLDER = "images"
FLASH_SCRIPT_STEMS = [
    "flash_all",
    "flash_all_lock",
    "flash_all_except_data_storage",
    "flash_all_except_storage",
]
FLASH_SCRIPT_NAMES = {f"{stem}{ext}" for stem in FLASH_SCRIPT_STEMS for ext in (".sh", ".bat")}


def default_scan_root():
    return ensure_shared_storage() if IS_TERMUX else Path.cwd()


def is_flashable_dir(path):
    try:
        entries = set(os.listdir(path))
    except OSError:
        return False
    return IMAGES_FOLDER in entries and any(name in entries for name in FLASH_SCRIPT_NAMES)


def find_roms(root):
    root = Path(root)
    results = []

    for current, dirs, files in os.walk(root):
        results.extend(Path(current) / f for f in files if f.endswith(ARCHIVE_EXTENSION))

        remaining_dirs = []
        for name in dirs:
            if name == "Android":
                continue
            full = Path(current) / name
            if is_flashable_dir(full):
                results.append(full)
            else:
                remaining_dirs.append(name)
        dirs[:] = remaining_dirs

    return results


def _safe_member_path(dest, name):
    parts = Path(name).parts
    if any(part in ("..", "") for part in parts):
        return None
    if len(parts) <= 1:
        return None
    candidate = Path(*parts[1:])
    dest_resolved = dest.resolve()
    resolved = (dest_resolved / candidate).resolve()
    if resolved != dest_resolved and dest_resolved not in resolved.parents:
        return None
    return candidate


def extract_rom(archive_path):
    archive_path = Path(archive_path)
    dest = archive_path.parent / f"{archive_path.stem}_extracted"

    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)

    with tarfile.open(archive_path, "r:gz") as tar:
        members = tar.getmembers()
        total = sum(m.size for m in members) or 1

        with Progress(
            "[white]Extracting...[/white]",
            BarColumn(),
            DownloadColumn(),
            TransferSpeedColumn(),
            TimeRemainingColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("extract", total=total)
            for member in members:
                new_name = _safe_member_path(dest, member.name)
                if new_name is None:
                    continue
                member.name = str(new_name)
                tar.extract(member, path=dest)
                progress.advance(task, member.size)

    if not is_flashable_dir(dest):
        console.print(f"\n[red]✗ '{archive_path.name}' is not a valid fastboot ROM archive[/red]\n")
        raise SystemExit(1)

    return dest
