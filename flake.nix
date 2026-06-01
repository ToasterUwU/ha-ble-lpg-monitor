{
  description = "Development environment for HA BLE LPG Monitor";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs = { nixpkgs, flake-utils, ... }:
    flake-utils.lib.eachDefaultSystem (system:
      let
        pkgs = import nixpkgs { inherit system; };
        python = pkgs.python3;
      in
      {
        devShells.default = pkgs.mkShell {
          buildInputs = [
            (python.withPackages (ps: with ps; [
              bleak
              voluptuous
              unittestCheckHook # for running tests
            ]))

            pkgs.gemini-cli
          ];

          shellHook = ''
            echo "BLE LPG Monitor Development Shell"
            export PYTHONPATH=$PYTHONPATH:$(pwd)
          '';
        };
      }
    );
}
