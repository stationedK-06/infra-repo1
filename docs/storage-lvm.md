# Storage / LVM Notes

Point-in-time storage inventory for `worker01` after the Coolify/Postgres
deployment work on 2026-07-16.

## worker01 disk layout

`worker01` has a 2TB NVMe SSD, but Ubuntu initially allocated only a
100GB logical volume to `/`.

Observed layout:

```text
Disk: /dev/nvme0n1
Model: Lexar SSD NM620 2TB
Size: 1.9T usable

/dev/nvme0n1p1   1G    vfat        /boot/efi
/dev/nvme0n1p2   2G    ext4        /boot
/dev/nvme0n1p3   1.9T  LVM2_member ubuntu-vg
```

LVM state:

```text
PV: /dev/nvme0n1p3
VG: ubuntu-vg
VG size: 1.86T
VG free: 1.76T

LV: /dev/ubuntu-vg/ubuntu-lv
LV size: 100.00G
Mounted at: /
Filesystem: ext4
```

This means the machine really does have ~2TB installed; most of it is
currently unused free space inside `ubuntu-vg`.

## Why `df -h /` showed only ~98GB

`df` reports filesystem size, not physical disk size. Since `/` lives on
`/dev/mapper/ubuntu--vg-ubuntu--lv`, and that logical volume is only
100GB, `/` appeared as:

```text
/dev/mapper/ubuntu--vg-ubuntu--lv   98G   78G   15G  84% /
```

The remaining storage is not missing; it has not been assigned to a
logical volume yet.

## Expanding root

Add 500GB to `/`:

```bash
sudo lvextend -r -L +500G /dev/ubuntu-vg/ubuntu-lv
```

Use all remaining free space:

```bash
sudo lvextend -r -l +100%FREE /dev/ubuntu-vg/ubuntu-lv
```

Recommended default: add 500GB first, keep the rest free for future
separate volumes, VM storage, database storage, or rollback flexibility.

Verify after resizing:

```bash
df -h /
sudo lvs
sudo vgs
```

## Current large disk consumers

Observed before resizing:

```text
/var/lib/containerd   25G   Docker/BuildKit images and snapshots
/var/lib/libvirt      17G   VM images
/home/joohan          13G
/nix                  11G
```

Docker reported reclaimable data:

```text
Images:      14GB total, 9.7GB reclaimable
Build cache: 15.5GB reclaimable
```

Safe Docker cleanup:

```bash
sudo docker builder prune -af
sudo docker image prune -af
```

Do not delete `/var/lib/libvirt/images` unless the VM images there are
known to be disposable.
