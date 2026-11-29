# Privacy impact: 020-repository-hygiene

Draft, waiting at gate G3. Protected data touched: none. The system map marks the shell as holding protected data, because it displays it. This spec touches the shell only by ending the tracking of generated type files in its folder.

## Purpose
To keep generated files and test reports out of the repository, and to keep the README and the LICENSE file saying the same. No use of any data is added or changed.

## Minimum fields
No field is read, added or changed. The files that stop being tracked are type declarations that a build tool wrote, and one test report whose 45 tests were all skipped.

## Lineage
Nothing changes in how data reaches the shell or leaves it. The check that the second change adds reads the names of the tracked files, the ignore rules, the README and the LICENSE file. It reads no application data and calls no service.

## Retention
Unchanged for all data. The report and the generated files stay in the history of the repository, since history is not rewritten. The plan lists what the report holds.

## Access paths
None is added or removed. The workflow that runs the check reads the repository's contents and has no secret.

## Who can see what
Nobody sees anything they could not see before. The repository is public, so the files that stop being tracked stay readable in its history by anyone.
