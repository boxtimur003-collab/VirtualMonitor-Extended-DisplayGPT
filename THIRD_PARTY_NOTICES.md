# Third-party components included by the final GitHub Actions package

The Windows build job downloads, without modifying or re-signing, these upstream binaries:

- Virtual Display Driver 25.7.23, project source and license: https://github.com/VirtualDrivers/Virtual-Display-Driver
- NefCon 1.14.0, project source and license: https://github.com/nefarius/nefcon

The workflow copies the MIT license texts from both upstream repositories into the final `Windows/Drivers` folder. `windows/DRIVER-SOURCES.txt` records the pinned release download URLs.

The Windows virtual display driver is not authored by this project. The Android receiver and Windows sender are the original parts of this repository.
