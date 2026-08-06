# Add project specific ProGuard rules here.

# Keep React Native & Hermes core
-keep class com.facebook.hermes.reactnative.** { *; }
-keep class com.facebook.react.** { *; }
-keep class com.facebook.react.bridge.** { *; }
-dontwarn com.facebook.react.**

# Keep Expo Modules API
-keep class expo.modules.** { *; }
-dontwarn expo.modules.**

# Keep React Native Reanimated & Screens
-keep class com.swmansion.reanimated.** { *; }
-keep class com.swmansion.rnscreens.** { *; }
-keep class com.facebook.react.turbomodule.** { *; }

# Keep Async Storage & Safe Area
-keep class com.reactnativecommunity.asyncstorage.** { *; }
-keep class com.th3rdwave.safeareacontext.** { *; }
