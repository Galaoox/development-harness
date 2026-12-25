# Installation

The core can be inspected and tested in place. This repository does not install or register it and does not enable automatic loading.

1. Review the [component index](../README.md) and confirm the intended scope.
2. Review [configuration](configuration.md) to understand discovery, shadowing, and locked names without changing a running tool or profile.
3. Run the [offline checks](../scripts/harness/README.md) from the checkout in an authorized test environment. They do not load a host, use network services, or verify router behavior.
4. If planning a later switch, record the required evidence locally and use the [migration gate](migration.md).

Do not copy or link components into live discovery roots, edit profiles or startup settings, or enable automatic activation. A later installation or activation requires separate authorization.
