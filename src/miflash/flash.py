import os
import subprocess
import time
from pathlib import Path

from miflash.system import SYSTEM, console

SCRIPT_LABELS = {
    "flash_all": "Flash all [green]without[/green] locking bootloader",
    "flash_all_lock": "Flash all [red]with[/red] lock bootloader",
    "flash_all_except_data_storage": "Flash all [green]except[/green] data storage",
    "flash_all_except_storage": "Flash all [green]except[/green] storage",
}

NATIVE_EXTENSION = ".bat" if SYSTEM == "Windows" else ".sh"


def available_scripts(rom_dir):
    rom_dir = Path(rom_dir)
    return [rom_dir / f"{stem}{NATIVE_EXTENSION}" for stem in SCRIPT_LABELS if (rom_dir / f"{stem}{NATIVE_EXTENSION}").exists()]


def select_script(rom_dir):
    rom_dir = Path(rom_dir)
    scripts = available_scripts(rom_dir)

    if not scripts:
        sh_only = NATIVE_EXTENSION == ".bat" and any((rom_dir / f"{stem}.sh").exists() for stem in SCRIPT_LABELS)
        if sh_only:
            console.print("\n[red]✗ This ROM only ships .sh flash scripts — no .bat available for Windows[/red]\n")
        else:
            console.print("\n[red]✗ No flash scripts found in this ROM folder![/red]\n")
        raise SystemExit(1)

    for i, path in enumerate(scripts, start=1):
        console.print(f"\n [green]{i}[/green] - {SCRIPT_LABELS.get(path.stem, path.name)}")

    while True:
        choice = console.input("\nEnter your [green]choice[/green]: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(scripts):
            return scripts[int(choice) - 1]
        console.print("\n[red]Invalid choice![/red]")


def wait_for_device(fastboot_path):
    with console.status("[white]device not connected...[/white]", spinner="dots") as status:
        while True:
            try:
                result = subprocess.run([fastboot_path, "devices"], capture_output=True, text=True, timeout=5)
            except FileNotFoundError:
                console.print(f"\n[red]✗ fastboot not found at '{fastboot_path}'[/red]\n")
                raise SystemExit(1)
            except subprocess.TimeoutExpired:
                time.sleep(0.4)
                continue

            output = (result.stdout + result.stderr).lower()

            if "no permissions" in output:
                status.update("[red]no permission — check udev rules / device authorization[/red]")
            elif result.stdout.strip():
                console.print("\n[green]device connected[/green]\n")
                return
            else:
                status.update("[white]device not connected...[/white]")

            time.sleep(0.5)


def run_flash_script(script_path, fastboot_path):
    script_path = Path(script_path).resolve()
    env = {**os.environ, "PATH": os.path.dirname(fastboot_path) + os.pathsep + os.environ.get("PATH", "")}

    console.print("\nFlashing process will start now...\n")

    if script_path.suffix == ".bat":
        command = ["cmd", "/c", str(script_path)]
    else:
        command = ["bash", str(script_path)]

    result = subprocess.run(command, cwd=str(script_path.parent), env=env)

    if result.returncode != 0:
        console.print(f"\n[red]✗ Flashing failed (exit code {result.returncode})[/red]\n")
        raise SystemExit(result.returncode)

    console.print("\n[green]Flashing complete[/green]\n")
