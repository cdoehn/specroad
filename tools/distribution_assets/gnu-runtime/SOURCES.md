# GNU library sources for the offline NumPy wheels

The same two dynamically loaded GNU libraries are present in the pinned NumPy 2.2.6 wheel for CPython 3.10 and the four 2.3.5 wheels for CPython 3.11–3.14 on Linux x86-64. The ELF build IDs and SHA-256 of their executable .text sections match the CentOS 7.9.2009 binary RPMs below. Each binary RPM identifies its corresponding source RPM in its SOURCERPM header.

| Wheel library | Binary RPM | Corresponding source (complete SRPM, including the GCC source, distribution patches and RPM build recipe) |
| --- | --- | --- |
| libgfortran-040039e1-0352e75f.so.5.0.0 | [libgfortran5-8.3.1-2.1.1.el7.x86_64.rpm](https://vault.centos.org/7.9.2009/os/x86_64/Packages/libgfortran5-8.3.1-2.1.1.el7.x86_64.rpm) | [gcc-libraries-8.3.1-2.1.1.el7.src.rpm](https://vault.centos.org/7.9.2009/os/Source/SPackages/gcc-libraries-8.3.1-2.1.1.el7.src.rpm) |
| libquadmath-96973f99-934c22de.so.0.0.0 | [libquadmath-4.8.5-44.el7.x86_64.rpm](https://vault.centos.org/7.9.2009/os/x86_64/Packages/libquadmath-4.8.5-44.el7.x86_64.rpm) | [gcc-4.8.5-44.el7.src.rpm](https://vault.centos.org/7.9.2009/os/Source/SPackages/gcc-4.8.5-44.el7.src.rpm) |

`originals.json` records SHA-256, byte size and ELF identities. Keep the two unmodified source RPMs. They contain the preferred source and the scripts controlling compilation and installation. In a matching CentOS 7 x86-64 build environment with the BuildRequires in the spec files installed, use `rpmbuild --rebuild gcc-4.8.5-44.el7.src.rpm` and `rpmbuild --rebuild gcc-libraries-8.3.1-2.1.1.el7.src.rpm`. Use `rpm2cpio` and `cpio -id` to unpack the SRPMs or the resulting binary RPMs.

Wheel assembly changes library filenames and dynamic linker metadata. To use independently rebuilt shared objects with these wheels, take libquadmath.so.0.0.0 and libgfortran.so.5.0.0 from the x86-64 binary RPMs. In a writable copy of the installed wheel's numpy.libs directory run the following, supplying the rebuilt files. This shows the link names required by the unchanged OpenBLAS library. Compiler versions, stripping and ELF layout may affect whole-file hashes.

```sh
q=libquadmath-96973f99-934c22de.so.0.0.0
g=libgfortran-040039e1-0352e75f.so.5.0.0
cp /path/to/rebuilt/libquadmath.so.0.0.0 "$q"
cp /path/to/rebuilt/libgfortran.so.5.0.0 "$g"
patchelf --set-soname "$q" "$q"
patchelf --set-soname "$g" --replace-needed libquadmath.so.0 "$q" "$g"
```

libgfortran is licensed under GPL version 3 or later with the GCC Runtime Library Exception 3.1. libquadmath is licensed under LGPL version 2.1 or later. For electronic conveyance using the linked source servers SpecRoad exercises the library's later-version option under LGPLv3 and GPLv3 section 6(d). The original grants, notices and recipient freedoms are preserved. GPL-3.0.txt, LGPL-2.1.txt, LGPL-3.0.txt and GCC-exception-3.1.txt accompany this file. NumPy-NOTICES.txt supplements the original wheel notices with the matching NumPy source distribution texts, including Dragon4, libdivide, Highway, pocketfft and the random number generators. The original NumPy and py3langid wheels stay intact.

## GitHub Releases

Obtain [specroad-gnu-runtime-sources-v1.zip](https://github.com/cdoehn/specroad/releases/latest/download/specroad-gnu-runtime-sources-v1.zip) from the same GitHub Release as the binary distribution. The link opens the asset on the latest full release after publication. For prereleases or historical packages, open the matching [release](https://github.com/cdoehn/specroad/releases) and choose the asset by this name. The package manifest supplies its expected SHA-256. Core-only users do not need the archive.

GitHub Actions downloads the two pinned source RPMs from the original CentOS archive, checks the size and SHA-256 of each, includes their original sources and build scripts unchanged, and uploads one shared asset per release. The upstream links above also provide direct access to the matching complete sources. Keep the GitHub asset freely accessible alongside each binary for as long as required. Downstream distributors who convey the binaries on physical media can copy this same source archive onto the medium.

[GPLv3 §6](https://www.gnu.org/licenses/gpl-3.0.html#section6) · [LGPLv2.1 §4](https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html) · [LGPLv3](https://www.gnu.org/licenses/lgpl-3.0.html) · [GCC exception FAQ](https://www.gnu.org/licenses/gcc-exception-3.1-faq.html)
