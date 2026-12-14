#!/bin/sh
# Pattern scan of every tracked file. Patterns can miss things; names of people are not searched for. Run from the project folder.
echo "Scan of $(git ls-files | wc -l | tr -d ' ') tracked files, $(date -u +%FT%TZ)"
echo "Email addresses:"; git ls-files -z | xargs -0 grep -ohE '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}' | sort | uniq -c
echo "Phone-like numbers:"; git ls-files -z | xargs -0 grep -ohE '\(?[0-9]{3}\)?[ .-][0-9]{3}[ .-][0-9]{4}\b' | sort | uniq -c
echo "Key-like strings:"; git ls-files -z | xargs -0 grep -lE 'sk-[A-Za-z0-9]{20}|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY|ghp_[A-Za-z0-9]{30}' || echo none
echo "Files naming the local account:"; git ls-files -z | xargs -0 grep -il "$(id -un)" || echo none
