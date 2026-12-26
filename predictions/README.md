# How to read these files

* `PREREG_2026-12-24.md` and `predictions_2026-12-24.json`: six predictions, frozen. Never edited.
* `ADDENDUM_2026-12-24.md`: what a later review of our own model changed. P3 lost its support.

## About the commit hash

The registration quotes commit `e9fb7c2c69d1c2aa5485a711cfe51508a2aa5c56`. That is the hash in the private repository where it was written. Before publication the author's email address was removed from the history, and later drafts of the story were left out. Rewriting a commit changes its hash, so here the same tag, `prereg-2026-12-24`, points to a different commit.

The files did not change. Git names the full content of a commit with a tree hash, and it is the same in both repositories:

| Tag | Tree |
|---|---|
| `prereg-2026-12-24` | `14e0b1f05585bc6d32ca0f69276d9be4ef36fb4c` |
| `prereg-2026-12-24-stamped` | `0ac9a8f3efac1f85de60cc2a434d04d78aaf44ed` |

```bash
git rev-parse "prereg-2026-12-24^{tree}"
```

## What the dates prove

The commit dates come from the author's computer, so a stranger has to take them on trust. The first date anyone else can check is the publication of this repository, on 26 December 2026. That is four days after NASA announced that the coronagraph had met its requirement, and the registration says so: meeting the requirement is not one of the predictions.
