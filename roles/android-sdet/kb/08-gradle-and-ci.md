# Gradle builds and CI/CD for Android tests

_Last verified: 2026-12-10. Covers JD items: CI/CD integration (9 of 9), Gradle and Android build workflows, GitHub Actions, Bitrise, CircleCI, Jenkins, GitLab CI, Buildkite, emulators in CI, sharding, quality gates, Git._

## What it is and when the role uses it
All nine postings require putting tests into CI. The SDET owns the test stages: which tests run when, on what devices, within what time budget, and what blocks a merge.

## Key concepts
- **Gradle tasks**: `test<Variant>UnitTest` (JVM), `connected<Variant>AndroidTest` (all attached devices), `<device><Variant>AndroidTest` / `<group>Group<Variant>AndroidTest` (Gradle Managed Devices), `assemble<Variant>AndroidTest` (build test APK for device farms), `lint`, `check`.
- **Runner arguments**: `-Pandroid.testInstrumentationRunnerArguments.<key>=<value>` with keys `class`, `package`, `annotation`, `notAnnotation`, `size`, `numShards`, `shardIndex`, `clearPackageData`.
- **Gradle Managed Devices (GMD)**: emulators declared in the build, provisioned by Gradle. Automated Test Device (ATD) images (`aosp-atd`, `google-atd`) are headless and faster. Shard with `android.experimental.androidTest.numManagedDeviceShards=N` in `gradle.properties`. On CI without GPU add `-Pandroid.testoptions.manageddevices.emulator.gpu=swiftshader_indirect`.
- **Results**: JUnit XML in `build/outputs/androidTest-results/...` and `build/test-results/...`; HTML in `build/reports/`. Always upload both as CI artifacts, plus logcat and screenshots.
- **Caching**: Gradle build cache and configuration cache; `gradle/actions/setup-gradle` on GitHub Actions; AVD snapshot caching for emulator start.
- **Quality gates**: required checks on PR (unit + lint + smoke UI), coverage or flake budgets on merge, full regression nightly and pre-release.

## Procedures and commands
```bash
./gradlew testDebugUnitTest --tests '*LoginViewModelTest*'
./gradlew connectedDebugAndroidTest -Pandroid.testInstrumentationRunnerArguments.class=com.example.LoginTest
./gradlew connectedDebugAndroidTest -Pandroid.testInstrumentationRunnerArguments.annotation=com.example.Smoke
./gradlew connectedDebugAndroidTest -Pandroid.testInstrumentationRunnerArguments.notAnnotation=androidx.test.filters.FlakyTest
./gradlew assembleDebug assembleDebugAndroidTest     # APKs for Test Lab / BrowserStack
./gradlew pixel6api34DebugAndroidTest                # managed device
```
GMD declaration (Kotlin DSL; Google's docs show `localDevices`, newer AGP also accepts `allDevices { create<ManagedVirtualDevice>(...) }`):
```kotlin
android { testOptions { managedDevices {
  localDevices { create("pixel6api34") { device = "Pixel 6"; apiLevel = 34; systemImageSource = "aosp-atd" } }
  groups { create("ci") { targetDevices.add(devices["pixel6api34"]) } }
} } }
```
GitHub Actions with an emulator (ReactiveCircus action):
```yaml
jobs:
  instrumented:
    runs-on: ubuntu-latest
    strategy: { matrix: { api: [29, 34] }, fail-fast: false }
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with: { distribution: temurin, java-version: 17 }
      - uses: gradle/actions/setup-gradle@v4
      - name: Enable KVM
        run: |
          echo 'KERNEL=="kvm", GROUP="kvm", MODE="0666", OPTIONS+="static_node=kvm"' | sudo tee /etc/udev/rules.d/99-kvm4all.rules
          sudo udevadm control --reload-rules
          sudo udevadm trigger --name-match=kvm
      - uses: reactivecircus/android-emulator-runner@v2
        with:
          api-level: ${{ matrix.api }}
          arch: x86_64
          target: google_apis
          disable-animations: true
          emulator-options: -no-snapshot-save -no-window -gpu swiftshader_indirect -noaudio -no-boot-anim -camera-back none
          script: ./gradlew connectedDebugAndroidTest
      - if: always()
        uses: actions/upload-artifact@v4
        with: { name: results-${{ matrix.api }}, path: "**/build/outputs/androidTest-results/**" }
```
Sharding across CI jobs: matrix `shard: [0,1,2,3]` and pass `numShards=4`, `shardIndex=${{ matrix.shard }}`.
Bitrise: steps `android-build-for-ui-testing` then `virtual-device-testing-for-android` (runs on Firebase Test Lab) or `avd-manager` + `wait-for-android-emulator` + `android-instrumented-test`. Jenkins/GitLab/Buildkite/CircleCI: same Gradle commands; need KVM-capable agents (CircleCI `android` machine images; Buildkite/Jenkins self-hosted with `/dev/kvm`) or offload devices to Test Lab/BrowserStack.

## Decision rules
- PR budget ≤ 15 min: unit + lint + smoke UI on one ATD emulator (or Test Lab with sharding). Full matrix nightly.
- Emulators in CI for speed and cost; device farms for OEM/OS breadth and release validation.
- Tests that fail on main block nobody but are fixed or quarantined within a day (see `10-flakiness-and-reliability.md`).
- Keep CI YAML thin; logic goes into Gradle tasks or scripts so it runs locally the same way.

## Pitfalls
- No KVM on the runner: emulator boots in minutes or never. Check `ls -l /dev/kvm`.
- `connectedAndroidTest` runs on *all* connected devices; with two attached, every test runs twice.
- Uploading only HTML reports; the JUnit XML is what tools (Xray, flake tracking, dashboards) need.
- Gradle daemon memory on CI: set `org.gradle.jvmargs=-Xmx4g` and limit workers if emulators share the machine.

## Sources
- Gradle Managed Devices: https://developer.android.com/studio/test/gradle-managed-devices
- Command-line tests: https://developer.android.com/studio/test/command-line
- android-emulator-runner: https://github.com/ReactiveCircus/android-emulator-runner
- GitHub hardware-accelerated Android virtualization: https://github.blog/changelog/2024-04-02-github-actions-hardware-accelerated-android-virtualization-now-available/
