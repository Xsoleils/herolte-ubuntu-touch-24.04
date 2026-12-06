# `camera.ubports` (`4.2.1`) crashes with `SIGSEGV` on close, QML orientation type error at `camera-app.qml:73`, and `fimc_is` `-EINVAL` on `herolte`

* **Target Projects:** `lomiri-camera-app` (`camera.ubports`), `media-hub`, `samsung-exynos8890` (`herolte`)
* **Device:** Samsung Galaxy S7 Exynos (`SM-G930F` / `herolte`)
* **OS Image:** Ubuntu Touch `24.04-1.x/arm64/android9plus/daily` — build `1021` (`Ubuntu 24.04.5 LTS`)
* **Click Version:** `camera.ubports` `4.2.1`
* **Kernel:** `Linux 3.18.140-ge697e3acd8b2`

## Summary

Photo (`4032x3024`, `2592x1458`) and MP4 video capture succeed on `herolte`, producing valid JPEG and MP4 files under `/home/phablet/Pictures/camera.ubports/` and `/home/phablet/Videos/camera.ubports/`. However, live QA testing on `24.04-1.x` revealed three runtime defects:
1. A QML assignment error in `camera-app.qml:73` when `OrientationReading` is `Undefined`, `FaceUp`, or `FaceDown`.
2. A `SIGSEGV` (`status=11/SEGV`) crash when the Camera app session stops, accompanied by a `media-hub-server` queued metatype error and a `sensorfwd` socket reset.
3. Repeated Exynos `fimc_is` `-22` (`-EINVAL`) buffer/dqbuf teardown errors in `dmesg`.

## Issue 1 — `camera-app.qml:73`: `Unable to assign [undefined] to int`

**Observed journal log:**
```text
aa-exec[11372]: file:///usr/share/click/preinstalled/camera.ubports/4.2.1/qml/camera-app.qml:73:5: Unable to assign [undefined] to int
```

**Verified source (`/usr/share/click/preinstalled/camera.ubports/4.2.1/qml/camera-app.qml:67-73`):**
```qml
    readonly property int sensorOrientation: orientationSensor.reading ? orientationSensor.reading.orientation : OrientationReading.TopUp
    readonly property var angleToSensorOrientation: {1 /* OrientationReading.TopUp */: 0,
                                                      4 /* OrientationReading.LeftUp */: 90,
                                                      2 /* OrientationReading.TopDown */: 180,
                                                      3 /* OrientationReading.RightUp */: 270}

    readonly property int sensorOrientationAngle: angleToSensorOrientation[sensorOrientation]
```

**Root Cause & Fix:** QtSensors `OrientationReading` also emits `Undefined` (`0`), `FaceUp` (`5`), and `FaceDown` (`6`). When the phone lies flat on a table or before the first orientation lock, `angleToSensorOrientation[sensorOrientation]` evaluates to `undefined` and fails assignment to `int`.
Fallback to `0` cleanly:
```qml
    readonly property int sensorOrientationAngle: angleToSensorOrientation[sensorOrientation] !== undefined ? angleToSensorOrientation[sensorOrientation] : 0
```

## Issue 2 — `SIGSEGV` on Camera App Stop & `media-hub` Metatype Error

**Observed journal logs (`journalctl -b`):**
```text
lomiri[4965]: [2026-12-06:19:52:32.528] qtmir.sessions: TaskController::onSessionStopping - sessionName=lomiri-camera-app
media-hub-server[4756]: QObject::connect: Cannot queue arguments of type 'Player::Client'
media-hub-server[4756]: (Make sure 'Player::Client' is registered using qRegisterMetaType().)
systemd[4185]: lomiri-app-launch--application-click--camera.ubports_camera_4.2.1--.service: Main process exited, code=killed, status=11/SEGV
systemd[4185]: lomiri-app-launch--application-click--camera.ubports_camera_4.2.1--.service: Failed with result 'signal'.
sensorfwd[3524]: sensorfw: [SocketHandler]: Socket error:  QLocalSocket::PeerClosedError
```

Note also minor noise from `camera.ubports_camera_4.2.1` querying `com.lomiri.libertine.Service` (blocked 8x by AppArmor).

## Issue 3 — Exynos `fimc_is` Kernel `-EINVAL` Errors (`dmesg`)

**Observed kernel errors across photo/video capture session:**
* `[32x] [@][@][0][ERR]fimc_is_ischain_isp_buffer_finish:4482:fimc_is_group_buffer_finish is fail(-22)`
* `[32x] [@][@][0][ERR]fimc_is_ixs_buffer_finish:796:fimc_is_ischain_isp_buffer_finish is fail(-22)`
* `[ 3x] [@][@][0][ERR]fimc_is_ssx_buffer_finish:869:fimc_is_sensor_buffer_finish is fail(-22)`
* `[ 1x] [@][@][0][V01][ERR]fimc_is_video_dqbuf:1308:vb2_dqbuf is fail(-22)`
* `[ 1x] [@][@][0][ERR]fimc_is_ssx_video_dqbuf:345:dqbuf is fail(-22)`
* `[ 7x] vdd_dispcam: Failed to create debugfs directory`
