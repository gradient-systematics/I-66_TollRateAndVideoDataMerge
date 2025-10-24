# Git Workflow Instructions

Follow this sequence to keep work in sync with GitHub. Refer to `.github/instructions/git_workflow.instructions.md` for detailed guidance and command conventions.

## 1. Sync Before You Start
- Fetch latest changes from `origin` and rebase your branch onto `main` so you work on the freshest code.

## 2. Create a Focused Branch
- Name feature branches clearly (e.g., `feature/<short-description>`); avoid coding directly on `main`.

## 3. Develop and Stage Changes
- Check status frequently, stage intentional files, and review staged diffs before committing.
- Write concise commit messages describing the change scope.

## 4. Publish for Review
- Push the branch with `git push -u origin <branch>` when you’re ready for feedback.
- Confirm with the team before using force-push (`git push -f`) to amend history.

## 5. Prepare for Merge
- Rebase on `main` again if the branch sits for a while.
- After approval, merge via the GitHub UI or fast-forward merge locally; avoid non fast-forward merges unless coordinated.

## 6. Versioned Releases
- When a release is ready, suggest (but never auto-run) the approved PowerShell command:`git status; git add .; git checkout -b v1.1.0; git commit -m "<message>"; git push -u origin v1.1.0`. Update version/message to fit the release.

## 7. Clean Up
- Delete merged branches locally and remotely to keep the repo tidy.
- Update `CHANGE_LOG.md` or release notes with key outcomes.

## 8. Tag Important Checkpoints
- Create annotated tags after major milestones to make them easy to find later:
	```powershell
	git tag -a v0.3.0 -m "Prototype with Excel pipeline"
	git push origin v0.3.0
	```
- Use descriptive prefixes for experiments (for example, `exp-scraper-v1`), and remove obsolete tags when they’re no longer needed:
	```powershell
	git tag -d exp-old
	git push origin :refs/tags/exp-old
	```
- Reference new tags in `CHANGE_LOG.md` so documentation and git history stay in sync.
