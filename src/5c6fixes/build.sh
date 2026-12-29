#!/bin/sh
# usage: B=toolchain/bin SDK=iPhoneOS9.3.sdk ./build.sh out.dylib
set -e
$B/clang -target armv7s-apple-ios6.0 -isysroot $SDK -fuse-ld=$B/ld -O1 -marm -fblocks -fno-stack-protector -w -dynamiclib -Wl,-U,_LBGetApplicationDocumentUsageInformation -Wl,-U,_objc_exception_throw skeuse_*.c compat_tbd/*.tbd -o "$1"
$B/ldid -S "$1"
