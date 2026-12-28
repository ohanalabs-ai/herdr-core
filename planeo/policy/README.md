# Scope policy experiment in Blood

Use this as a second implementation of a finite decision table. It runs independently of Herdr and the Python launcher. The table covers three synthetic tenants, four possible role IDs, an existing or absent grant subject, four possible tool IDs and an existing or absent requested subject. The three permitted combinations have row indexes 0, 82 and 164. All 189 others must be denied. A fourth tenant cannot authorize itself.

The last test explores all 3,125 five-event histories over issue, read, revoke, expire and replay. Only a read on an active grant releases information. Revocation and expiry are terminal in this proposed one-shot model. The HTTP fixture does not implement this lifecycle. It uses a single static lab grant for its lifetime. Do not treat the model as a proof of the connector, revocation, cryptography, memory safety, controller enforcement or tenant isolation.

## Reproduce

Use the official [Blood v0.0.25 release](https://github.com/anomalyco/blood/releases/tag/v0.0.25). I checked the Linux x86-64 archive against its published SHA-256 digest before testing. The VM skips the Clang requirement for native code.

```sh
lab="$(mktemp -d)"
curl -fsSL https://github.com/anomalyco/blood/releases/download/v0.0.25/blood-0.0.25-linux-x86_64.tar.gz -o "$lab/blood.tgz"
echo "0c5e90877eda2a174500dbe02f37b35b0c5e771a7e60919b3eb42cb517fd7e84  $lab/blood.tgz" | shasum -a 256 -c - &&
  tar -xzf "$lab/blood.tgz" -C "$lab"
cd planeo/policy
XDG_CACHE_HOME="$lab/cache" "$lab/blood" test --engine vm
```

Observed with Blood 0.0.25 on Linux x86-64

```text
ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0
```

On Apple Silicon use the matching release and its own published digest. Do not use the Linux checksum for another artifact. [Upstream](https://github.com/anomalyco/blood/tree/v0.0.25) describes the language as pre-alpha and warns about ownership gaps. Keep production authorization in an established policy service. Next compare generated traces against the running gateway and measure whether an expired grant can still read a cached record.
