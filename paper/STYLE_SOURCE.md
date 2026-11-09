# ACL style provenance

The files `style/acl.sty`, `style/acl_natbib.bst`, and the root-level
`acl_natbib.bst` copy are unchanged from
the official [acl-org/acl-style-files](https://github.com/acl-org/acl-style-files)
repository.

- Upstream revision: `d5adc823ff0f80f98c80405ca0ab66c68e684409`
- Retrieved: 2026-11-09
- `acl.sty` SHA-256:
  `19DFEDDC2C0E448F3926A0BEF048A9DB3F3611B46265B760CAABD7ADA4F361DE`
- `acl_natbib.bst` SHA-256:
  `6FBB306202290F4B68E74AC1460A8B27398500CB6DFEB4492E74C457EAE7CD1E`

The root-level bibliography-style copy is required because `acl.sty` declares
`acl_natbib` by package name. The report loads the package using
`\usepackage[review]{style/acl}` so author information is anonymized and review
line numbers are enabled.
