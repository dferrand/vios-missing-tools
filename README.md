# VIOS Missing Tools

`lssea` reports Shared Ethernet Adapters and IP interfaces. `lsnpiv` reports virtual Fibre Channel mappings and physical Fibre Channel status.

## Example output

These terminal screenshots show the scripts running with simulated VIOS data.

![lssea showing a shared Ethernet adapter, VLANs, and an active IP interface](docs/screenshots/lssea.png)

![lsnpiv showing two virtual Fibre Channel mappings and a physical port](docs/screenshots/lsnpiv.png)

## Build in GitHub Actions

In **Actions → Build VIOS package**, select **Run workflow** and enter the four-part fileset version. The workflow builds on Ubuntu with Python 3 and checks that the BFF can be extracted, that the scripts and manual pages match the source, and that the control archive declares the restricted-shell links. Download the artifact to get the `.bff` image and `LICENSE`.

To build locally on Linux:

```sh
python3 packaging/build.py 0.1.0.0
```

The image is written to `dist/vios.missing.tools.0.1.0.0.bff`. The Linux verification checks archive structure and contents. Installer compatibility still needs a test VIOS.

## Release on GitHub

Tag the commit to release with `v` followed by the four-part VIOS fileset version. Use a higher fileset version for each update you distribute.

```sh
git tag -a v0.1.0.0 -m 'Release 0.1.0.0'
git push origin v0.1.0.0
```

The tag runs the same build and checks. A successful run creates a draft under **Releases** with generated release notes, the verified `.bff`, and `LICENSE`. Install and verify that BFF on a test VIOS using the steps below, then review the draft and publish it. Manual workflow runs produce downloadable Actions artifacts without creating a release.

## Install and verify on VIOS

Transfer the image to a dedicated directory on the VIOS host. As `padmin`, list the image and install it:

```sh
updateios -list -dev /home/padmin/vios-tools
updateios -install -dev /home/padmin/vios-tools
lssea
lsnpiv
oem_setup_env
lssea
lsnpiv
```

The `vios.missing.tools.rte` fileset installs the commands in `/usr/bin`
and declares symbolic links in `/usr/ios/utils` for the restricted shell.
Run `man lssea` and `man lsnpiv` from either shell. English pages are
installed under `/usr/ios/man/en_US/man1` and `/usr/ios/man/EN_US/man1`
for the VIOS lookup and under `/usr/share/man/man1` for AIX and the
VIOS wrapper's fallback. Verify the command links and page lookup
on a test VIOS before distributing the image.

## License

This project is licensed under the GNU General Public License, version 2.
See [LICENSE](LICENSE) for the full text.

`lssea` was adapted from [bolinches/lssea](https://github.com/bolinches/lssea),
whose upstream README credits Mathias Kabiersch for the original script.
