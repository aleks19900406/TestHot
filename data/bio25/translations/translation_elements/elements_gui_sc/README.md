# BIO2X Elements GUI Application Scene Composer solution

## Versioning

In order to support versioning which includes asset generation conditions, there must be binary assets present in `Solution/Resources/Versions`.
If those assets are missing, add them by:

* running `CMake configure`,
* manually copying bin files from `Scripts/resources/dummy_versions`,
* running Scene Composer with provided batch file.

With this step, only dummy version files will be added. Those do not represent any valid version.
Valid version can only be obtained during build process.

### Building

In order to embed valid versions in the asset binary, the build process checks for the versions of all repositories that the asset binary depends on. Those are:

* CGI studio (Contains Candera framework and all built-in behaviors)
* CGI addons (Contains custom behaviors)
* Application (Contains a set of widgets - behaviors, needed by SCHost dll, based on which the asset binary is generated)
* Scene Composer solution (this repository, containing the solution)

In order to be able to generate version assets, one needs a Python3 interpreter and all dependencies, listed in `Scripts/requirements.txt`.

## Developer note

### Scene structuring

Scenes are structures in multiple conceptual layers as directed by shadowing.

#### Layer 1

The layer spans from index 0 up to index 5000, the last being the layer off-screen camera associated scene.

In this layer, the majority of scenes are present.

* Background with home scene
  The scene is given the index 0
* Production menu scenes and FCT scenes
  All scenes are given the index 1
* Brand splash
  The scene is given the index 2
* Clock scene
  The scene is given the index 10
* Program scene
  The scene is given the index 20
* All settings scenes
  Scenes are given indexes in range [200-350]

#### Layer 2

The layer spans from index 5001 up to index 10000, the last being the layer off-screen camera associated scene.

Scenes, present in this layer:

* Navigation corner
  The scene is given the index 5001
* Running edit pop-up scene
* Camera view scene
* Plus menu scene
* Direct Access Menu

#### Layer 3

The layer spans from index 10001 up to index 15000, the last being the layer off-screen camera associated scene.

Scenes, present in this layer:

* Cleaning wizard pop-up scenes
* Setting edit pop-up scenes
* User input pop-up scenes

#### Layer 4

The layer spans from index 15001 up to index 20000

Scenes, present in this layer:

* Notification pop-up scenes
* Error pop-up scene
* Status corner scene


## Missing translations

### Onboarding

* _LET'S GET STARTED_
* _Elevate..._
* _Choose from..._
