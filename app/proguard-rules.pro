# Nothing in this app is reflection-based any more. The page bridge is a bundled
# WebExtension that GeckoView loads from assets/, not an `@JavascriptInterface`
# object, and every delegate is registered by direct reference, so R8 has nothing
# it could strip that the code does not already reach. Kept as an (empty) rules
# file because the release build type references it.
