{ pkgs ? import <nixpkgs> {} }:

pkgs.mkShell {
  buildInputs = with pkgs; [
    python311
    python311Packages.pip
    python311Packages.requests
    python311Packages.aiohttp
    python311Packages.brotli
    python311Packages.brotlicffi
    python311Packages.certifi
    python311Packages.cffi
    python311Packages.charset-normalizer
    python311Packages.fake-useragent
    python311Packages.idna
    python311Packages.multidict
    python311Packages.pycparser
    python311Packages.pysocks
    python311Packages.urllib3
    python311Packages.wrapt
    python311Packages.yarl

    # Dev tools
    ruff
    pyright
    prek
  ];

  shellHook = ''
    export PYTHONPATH="$PWD/.venv/lib/python3.11/site-packages:$PYTHONPATH"

    # Create venv if it doesn't exist
    if [ ! -d .venv ]; then
      python -m venv .venv
    fi

    source .venv/bin/activate

    # Install howlongtobeatpy (not in nixpkgs)
    if ! python -c "import howlongtobeatpy" 2>/dev/null; then
      pip install --quiet howlongtobeatpy==1.0.5
    fi

    echo "✓ Python environment ready"
    echo "✓ Ruff, Pyright, and Prek available for pre-commit hooks"
  '';
}
