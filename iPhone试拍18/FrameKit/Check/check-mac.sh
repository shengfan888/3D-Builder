#!/bin/bash
# Optional local checks only. No signing, provisioning, installation or account access.
set -euo pipefail
cd "$(dirname "$0")/.."
temp="$(mktemp -d -t FrameKitCheck)"
echo "检查输出目录 $temp"
xcodebuild -version
xcodebuild -project FrameKit.xcodeproj -scheme FrameKit -configuration Debug \
  -destination 'generic/platform=iOS' -derivedDataPath "$temp/Derived" \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO build
xcrun --sdk macosx swiftc -swift-version 5 -parse-as-library \
  FrameKit/Model.swift FrameKit/Files.swift Check/PhotoTest.swift \
  -o "$temp/photo-check"
"$temp/photo-check" "$PWD/FrameKit/Examples"
echo "本机编译和样本检查完成。相机与网盘仍需在 iPhone 上检查。"

