# CS2680 Fall 2026 — Local Course Pack

This workspace organizes the public CS2680 schedule, lecture slides, assignment specifications, and scheduled readings. Start with [`schedule.md`](schedule.md); [`course.json`](course.json) is the machine-readable source catalog.

## Refresh the local pack

The public course pages, slides, assignment specifications and starter archives, and scheduled readings are mirrored under `materials/`. To refresh them from a machine with internet access, run:

```sh
python3 tools/fetch_materials.py
```

The fetcher uses four concurrent transfers by default, resumes partial downloads, and verifies PDF/archive signatures. It does not sign in, bypass access controls, or fetch videos. Existing files are kept unless `--force` is supplied. For a no-network inventory of files still missing, run `python3 tools/fetch_materials.py --check`.

Some readings are web pages and may depend on remote images, styles, or scripts even when their HTML snapshot is saved. YouTube items remain links. The Assignment 3 and Assignment 4 student-sharing slide decks are marked protected by the course site and are intentionally not mirrored; access them through authorized course channels.

## Scope and attribution

The schedule reflects the Fall 2026 public course site as inspected on December 19, 2026. Course-owned pages and slides are included by source URL in the catalog; external readings retain their authors' and publishers' rights and are included only as public source snapshots or open-access papers. Use the source links for current versions and any access restrictions. This pack does not include Harvard-only compute resources, private repositories, Canvas content, or student submissions.

