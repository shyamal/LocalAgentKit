// swift-tools-version: 6.2
import PackageDescription

let package = Package(
  name: "DocumentLocalityChecks", platforms: [.macOS("26.4")],
  dependencies: [.package(path: "../..")],
  targets: [
    .testTarget(
      name: "DocumentLocalityTests",
      dependencies: [
        .product(name: "LocalAgentKitCore", package: "LocalAgentKit"),
        .product(name: "LocalAgentKitRuntime", package: "LocalAgentKit"),
        .product(name: "LocalAgentKitProviders", package: "LocalAgentKit"),
        .product(name: "LocalAgentKitTools", package: "LocalAgentKit"),
      ])
  ])
