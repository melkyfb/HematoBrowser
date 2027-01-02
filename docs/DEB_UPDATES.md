# Authenticated DEB release provenance

Tagged releases after this milestone attest the exact Linux x86-64 DEB
in the same GitHub/Sigstore bundle as the Linux TAR.GZ and BIN. The signing
job independently checks the SHA-256 companion, package name
`hemato-browser`, Debian version derived from the exact release tag,
architecture `amd64`, installed version and source revision stamps, and
the Bloodium gitlink stamp against the validated archive. It verifies
each subject using the fixed repository identity, workflow, tagged source
commit and hosted-runner policy before publishing the release.

The shared bundle filename remains unchanged for existing portable clients.
A prior release bundle that attests only TAR.GZ/BIN cannot authenticate
the DEB; checksum alone is not authentication. A DEB still requires
explicit package-manager installation at this milestone. No new privileged
installer or automatic system update has been enabled by this infrastructure
change.
