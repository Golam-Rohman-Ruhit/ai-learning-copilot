# Git and Version Control Basics

## Why Version Control

Version control records changes to files over time, so you can see what changed, revert mistakes, and collaborate without overwriting each other's work. Git is the dominant tool; GitHub hosts repositories in the cloud.

## Core Concepts

A repository is the project plus its history. A commit is a snapshot of the project with a message describing the change. The working directory is your current files; the staging area collects changes for the next commit.

## Basic Workflow

git init            # start a repository
git add file.py     # stage changes
git commit -m "type: description"   # record the snapshot
git status          # see current state
git log             # view history

## Branches

Branches are parallel lines of development. Create a branch for a feature, work without disturbing the main line, then merge:

git switch -c feature-name
git switch main
git merge feature-name

## Remotes and Collaboration

Remotes are copies of the repository on a server. Push uploads commits; pull downloads them:

git push origin main
git pull

When two people edit the same lines, git reports a merge conflict, which must be resolved by hand.

## Good Practices

- Commit small, logical changes with clear messages.
- Use conventional prefixes: feat, fix, refactor, docs, test, chore.
- Never commit secrets (API keys, passwords); use environment variables and a .gitignore file.

## Review Questions

- What is the difference between staging and committing?
- Why should API keys never be committed?
