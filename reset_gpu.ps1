$id = 'PCI\VEN_1002&DEV_744C&SUBSYS_53081849&REV_CC\6&51CBCC3&0&00000009'
Write-Host "Disabling AMD RX 7900 XT..."
Disable-PnpDevice -InstanceId $id -Confirm:$false
Start-Sleep 3
Write-Host "Re-enabling AMD RX 7900 XT..."
Enable-PnpDevice -InstanceId $id -Confirm:$false
Start-Sleep 2
Write-Host "GPU reset complete"
