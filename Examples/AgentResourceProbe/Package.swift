// swift-tools-version: 6.2
import PackageDescription

let package = Package(
  name: "AgentResourceChecks", platforms: [.macOS("26.4")], dependencies: [.package(path: "../..")],
  targets: [
    .target(
      name: "AgentResourceChecks",
      dependencies: [
        .product(name: "LocalAgentKitCore", package: "LocalAgentKit"),
        .product(name: "LocalAgentKitRuntime", package: "LocalAgentKit"),
        .product(name: "LocalAgentKitTools", package: "LocalAgentKit"),
      ], path: "Probe"),
    .testTarget(
      name: "AgentResourceTests",
      dependencies: [
        "AgentResourceChecks", .product(name: "LocalAgentKitProviders", package: "LocalAgentKit"),
      ], path: "Tests"),
  ])
