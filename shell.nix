{ pkgs ? import <nixpkgs> {} }:

let
  libs = with pkgs; [
    portaudio
    libpulseaudio
    stdenv.cc.cc.lib
    zlib
    zstd
    glib
    libGL
    libglvnd
    libxkbcommon
    fontconfig
    freetype
    dbus
    libx11
    wayland
  ];
in
pkgs.mkShell {
  buildInputs = with pkgs; [
    python312
    qt6.qtwayland
  ] ++ libs;

  shellHook = ''
    export LD_LIBRARY_PATH="${pkgs.lib.makeLibraryPath libs}:$LD_LIBRARY_PATH"
    export QT_QPA_PLATFORM=wayland
  '';
}
