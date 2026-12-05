"""Constants of the Ruepp BliKVM integration."""

from datetime import timedelta

DOMAIN = "ruepp_blikvm"
UPDATE_INTERVAL = timedelta(seconds=10)

PERMISSION_VIEW = "kvm.view"
PERMISSION_INPUT = "kvm.input"
PERMISSION_POWER = "host.power"
PERMISSION_FORCE = "host.power.force"
PERMISSION_MEDIA = "media.use"
PERMISSION_SWITCH = "switch.select"

# The internal flash disk is managed by the device and is not an installation image.
FLASH_DISK_IMAGE = "virtual_disk.img"
NO_MEDIA = "none"
