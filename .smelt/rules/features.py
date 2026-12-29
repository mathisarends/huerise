from smelt.rules import calls, require

require(
    "project/feature-registration",
    calls.to("fastapi_canon.Feature")
    .in_package("huerise.features")
    .only_in_modules("huerise.features.*.feature"),
    hint="Register the feature's providers and routers in its feature.py.",
)
