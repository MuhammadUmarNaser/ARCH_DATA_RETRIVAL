# Task 3 - Lost Data Retrieval (Safe Lab)

This project gives you a **safe, repeatable lab** for simulating accidental deletion and documenting recovery attempts on NTFS/FAT32 using tools like Recuva and TestDisk.

## What is included

- `main.py` - Python helper to create test files, simulate deletion, and verify recovered files.
- `recovery_gui.py` - Tkinter GUI for running the same workflow without CLI flags.
- `reports/recovery_report_template.md` - Fill-in template for your assignment report.

## Safety rules (important)

1. Use only a test folder, VHD, or removable drive with non-sensitive dummy data.
2. Never run recovery scans against your system drive unless explicitly required.
3. After deletion, avoid writing new data to that same test volume before recovery.
4. Keep screenshots/logs for evidence.

## Run with GUI (recommended)

Double-click `run_gui.bat` from File Explorer, or run:

```powershell
.\run_gui.bat
```

Direct Python launch (alternative):

```powershell
py -3 recovery_gui.py
```

Use the buttons in this order:
1. `Init`
2. `Prepare scenario` (choose `ntfs` or `fat32`)
3. `Delete files`
4. `Verify recovered files` (after Recuva/TestDisk recovery)

The log panel shows success/errors and where output files are written.

## Quick start (CLI)

```powershell
py -3 main.py init --force
py -3 main.py prepare ntfs --force
py -3 main.py prepare fat32 --force
py -3 main.py delete ntfs --count 3
py -3 main.py delete fat32 --count 3
```

This creates a `recovery_lab` folder with:
- baseline manifests (`manifest_before_delete.csv`)
- deletion logs (`delete_log_ntfs.txt`, `delete_log_fat32.txt`)

## Suggested practical workflow

### A) NTFS scenario

1. Create an NTFS test volume (USB or VHD).
2. Copy `recovery_lab/scenario_ntfs/data` into that NTFS volume.
3. Delete files there (you can use the script-generated deletion log as your target list).
4. Run Recuva or TestDisk against that NTFS volume.
5. Export recovered files to a **different** location.
6. Verify quality:

```powershell
py -3 main.py verify --recovered-path "C:\path\to\recovered_ntfs" --manifest "recovery_lab\scenario_ntfs\manifest_before_delete.csv" --output "recovery_lab\artifacts\recovery_results_ntfs.csv"
```

### B) FAT32 scenario

1. Create a FAT32 test volume (USB or VHD).
2. Copy `recovery_lab/scenario_fat32/data` into that FAT32 volume.
3. Delete files on FAT32 volume.
4. Run Recuva or TestDisk scan.
5. Recover to another location.
6. Verify:

```powershell
py -3 main.py verify --recovered-path "C:\path\to\recovered_fat32" --manifest "recovery_lab\scenario_fat32\manifest_before_delete.csv" --output "recovery_lab\artifacts\recovery_results_fat32.csv"
```

## Recuva checklist

- Select file type: `All Files` for comprehensive scan.
- Select location: specific NTFS/FAT32 test volume.
- Enable deep scan for harder recovery cases.
- Export scan/recovery results and take screenshots.

## TestDisk/PhotoRec checklist

- Choose target disk/partition carefully.
- Select partition type correctly (usually Intel/PC for MBR).
- Use file-system aware recovery options where applicable.
- Recover output to a separate destination.

## Deliverables for your report

Use `reports/recovery_report_template.md` and attach:
- commands used
- screenshots from Recuva/TestDisk
- deleted file log
- verification CSV output
- final comparison: NTFS vs FAT32 recovery rate and file integrity

## Notes

- Recovery success depends on fragmentation, overwrite activity, and file-system metadata state.
- Hash matches (`exact`) in verification output indicate intact recovery.
