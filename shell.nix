{ pkgs ? import <nixpkgs> {} }:

pkgs.mkShell {
  buildInputs = with pkgs; [
    python311
    python311Packages.pip
    python311Packages.requests
    python311Packages.urllib3
    python311Packages.beautifulsoup4

    # Dev tools
    ruff
    pyright
    prek
  ];
}
