
#!/bin/bash
set -e

git clone --depth 1 -b stable https://github.com/flutter/flutter.git /tmp/flutter-sdk

export PATH="/tmp/flutter-sdk/bin:$PATH"

flutter config --enable-web
flutter create . --platforms web
flutter pub get
flutter build web
