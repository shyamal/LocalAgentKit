// swift-tools-version: 6.2
import PackageDescription

let package = Package(
  name: "ModelLifecycle",
  platforms: [.macOS("26.4")],
  dependencies: [.package(path: "../..")],
  targets: [
    .executableTarget(
      name: "ModelLifecycle",
      dependencies: [
        .product(name: "LocalAgentKitCore", package: "LocalAgentKit"),
        .product(name: "LocalAgentKitProviders", package: "LocalAgentKit"),
      ]),
    .testTarget(name: "ModelLifecycleTests", dependencies: ["ModelLifecycle"]),
  ])
