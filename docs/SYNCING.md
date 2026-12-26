# Using Rature on several computers

Rature syncs nothing itself: no account, no server, no network. It keeps
its data in one folder, and a tool that copies whole files between
computers can share that folder. This page explains how to set it up and
what Rature does with what the sync tool brings.

## Sync tools

Any tool that copies whole files should work, but Rature recognizes the
conflict copies of only two of them:

- [Syncthing](https://syncthing.net/).
- [pCloud](https://www.pcloud.com/), through its **Sync** feature, which
  keeps a real local folder. Do not use the virtual drive
  `~/pCloudDrive`.

The merge described below is covered by tests in which two devices share
one folder, the folder standing in for the sync tool. No sync tool has yet
been tried with Rature on two real computers: the tests cover the merge,
not the tools.

[Filen](#filen) creates no conflict copy, and has a section of its own.

## Setting it up

On the first computer, the one that already holds your data:

1. Share an empty folder with your sync tool, for example `~/Sync/rature`.
   With pCloud, add it as a sync pair in the **Sync** tab.
2. In Rature, open **Data Folder…** in the main menu, choose **Choose a
   Folder…** and pick that folder.
3. Confirm **Copy Data Here**. Your data, and your archives, are copied
   into it.

On each other computer:

1. Share the same folder on this computer (in Syncthing, accept it; in
   pCloud, add the same sync pair) and **wait until its first sync has
   finished**: `data.json` must be in the folder before you go on. A
   folder still empty at this point would start this computer on an
   empty day.
2. In Rature, choose the same folder through **Data Folder…**, then
   **Use This Folder**. If this computer already had data, its data file
   is copied under a dated name and left where it was, never deleted, and
   its archives stay in its previous folder.

## Temporary files

Keep the temporary files a crash may leave behind on the computer where it
happened. With Syncthing, add this line to the folder's `.stignore`. With
pCloud, add it to the list of excluded files in pCloud's settings, on each
computer: that setting stays on the computer where it is made.

```text
.*.tmp
```

## How Rature merges

Rature reads the data again before every change, and every 5 seconds while
its window is open, and merges what another computer wrote with what it
holds, task by task: the most recent change to each one wins, and a
change the sync tool overwrote comes back, even one made while Rature was
closed. The design is in
[ADR 0010](adr/0010-merge-across-devices.md).

When both computers change the data before the sync tool has carried it
across, a tool that keeps both versions creates a conflict copy, and
Rature shows a banner until you remove it; it never reads, merges or
deletes a conflict copy.

Which folder is used stays a setting of each computer: it never travels
with the data ([ADR 0009](adr/0009-sync-through-a-chosen-folder.md)).

## When something looks wrong

Switch on **Detailed Log** in **Preferences** on each computer, then do
again what went wrong. Each session's file lists every read of the data
file with its size and the time the sync tool gave it, every merge and
every write, without any task text. **Open Log Folder** shows the files;
the times carry their UTC offset, so that two computers' files can be read
side by side. More in the
[README](../README.md#troubleshooting).

## Filen

[Filen](https://filen.io/) keeps a real local folder too, and creates no
conflict copy: the merge above is what keeps both computers' changes.
Like the other tools, Filen has not yet been tried with Rature on two
real computers.

Filen's desktop client does not start by itself on Linux, and a sync tool
that is not running syncs nothing. [`contrib/filen/`](../contrib/filen/README.md)
holds an optional script that installs Filen if it is missing and starts
it hidden at login, and a NixOS module that does the same.
