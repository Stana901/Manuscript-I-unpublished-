import qupath.lib.objects.PathObjects
import qupath.lib.scripting.QP
import qupath.lib.objects.PathCellObject // Needed to check parent type and get nucleus ROI
import qupath.lib.objects.PathDetectionObject // Spots are usually detection objects
import qupath.lib.objects.PathObject    // General object type
import qupath.lib.objects.classes.PathClass
import qupath.lib.roi.ROIs             // Needed for class creation workaround
import java.awt.Color                  // For setting colors

// ---- Configuration ----
// *** STEP 1: Set this to the EXACT class name of your Channel 1 spots ***
def sourceSpotClassNameCh1 = "Subcellular spot: Channel 1 object" // MODIFY THIS!!!

// *** STEP 2: Define the desired OUTPUT class names for Channel 1 spots ***
// Option A: Use the same names as before (spots from both channels will end up in these classes)
// def insideNucleusClassNameCh1 = "Inside Nucleus"
// def outsideNucleusClassNameCh1 = "Outside Nucleus"
// Option B: Use channel-specific names (recommended for clarity)
def insideNucleusClassNameCh1 = "Ch1 Inside Nucleus"
def outsideNucleusClassNameCh1 = "Ch1 Outside Nucleus"

// Define colors for the new classes (optional)
def insideColorCh1 = Color.ORANGE // Different color for Ch1 Inside
def outsideColorCh1 = Color.CYAN   // Different color for Ch1 Outside

// *** STEP 3: Define the desired OUTPUT measurement column name for Channel 1 spots ***
// Option A: Use the same name (will overwrite previous values if run on same image)
// def locationMeasurementNameCh1 = "Location (Nucleus)"
// Option B: Use channel-specific name (recommended)
def locationMeasurementNameCh1 = "Location Ch1 (Nucleus)"

// Define numeric values for the measurement (usually keep these as 1.0/0.0)
def valueInside = 1.0
def valueOutside = 0.0
// ---------------------

// Get current data
def imageData = getCurrentImageData()
if (imageData == null) { print "No image open!"; return }
def hierarchy = imageData.getHierarchy()

// --- Get/Create PathClasses and Set Colors ---
println "Setting up classification classes for Channel 1..."

// Function to get/create a class and set its color (using older API)
def setupClassificationClass(String className, Color color) {
    PathClass pClass = QP.getPathClass(className)
    if (pClass == null) { // Create if it doesn't exist using workaround
        print "Creating classification class: $className"
        def tempROI = ROIs.createRectangleROI(0, 0, 1, 1, null)
        def tempObj = PathObjects.createAnnotationObject(tempROI)
        tempObj.setPathClass(QP.getPathClass(className))
        pClass = QP.getPathClass(className)
        if (pClass == null) { print "ERROR: Failed to create class $className implicitly."; return null }
    }
    pClass.setColor(color.getRGB())
    println "Class '$className' ready with color $color."
    return pClass
}

// Get the source spot PathClass object ONCE
PathClass sourceSpotClassCh1 = QP.getPathClass(sourceSpotClassNameCh1)
if (sourceSpotClassCh1 == null) {
     print "ERROR: Source spot class '$sourceSpotClassNameCh1' not found in project. Cannot continue."
     return
}

// Setup the OUTPUT classes for Channel 1
PathClass insideNucClassCh1 = setupClassificationClass(insideNucleusClassNameCh1, insideColorCh1)
PathClass outsideNucClassCh1 = setupClassificationClass(outsideNucleusClassNameCh1, outsideColorCh1)

if (insideNucClassCh1 == null || outsideNucClassCh1 == null) {
     print "ERROR: Failed to set up Channel 1 output classification classes. Cannot continue."
     return
}
println "Classification classes ready."
// --------------------------------------------

// --- Get the Channel 1 spot detections ---
// Filter by comparing PathClass objects
def spotsCh1 = getDetectionObjects().findAll { it.getPathClass() == sourceSpotClassCh1 } // Use getPathClass()

if (spotsCh1.isEmpty()) {
    print "No detection objects found with class '$sourceSpotClassNameCh1'. Check configuration or run spot detection first."
    // Optional check for annotations if detections are empty:
    def spotAnnotations = getAnnotationObjects().findAll{ it.getPathClass() == sourceSpotClassCh1 }
    if (!spotAnnotations.isEmpty()) { print "Note: Found ${spotAnnotations.size()} ANNOTATIONS with class '$sourceSpotClassNameCh1'. If these are your spots, change getDetectionObjects() to getAnnotationObjects() in the script." }
    return
}
println "Found ${spotsCh1.size()} spots with class '$sourceSpotClassNameCh1' to process."
// -----------------------------

// --- Re-classify Channel 1 Spots AND Add Measurement ---
println "Processing Channel 1 spots: Re-classifying and adding location measurement..."
int countInside = 0
int countOutside = 0 // Counts spots confirmed outside a valid nucleus
int countErrorOrOutside = 0 // Counts spots classified 'Outside' due to errors or being outside
int countNoParent = 0
int countParentNotCell = 0
int countNoNucROI = 0
int countSpotROIError = 0

spotsCh1.each { spot -> // Iterate through Channel 1 spots
    def spotROI = spot.getROI()
    if (spotROI == null || spotROI.isEmpty()) {
        println "Warning: Skipping spot with null or empty ROI: $spot"
        countSpotROIError++
        spot.setPathClass(outsideNucClassCh1) // Classify as Ch1 Outside on error
        spot.getMeasurementList().addMeasurement(locationMeasurementNameCh1, valueOutside) // Add measurement
        countErrorOrOutside++
        return // Continue to next spot
    }
    def spotCentroidX = spotROI.getCentroidX()
    def spotCentroidY = spotROI.getCentroidY()

    def parent = spot.getParent()
    boolean isInside = false // Default to outside
    double locationValue = valueOutside // Default measurement value

    if (parent == null) {
        countNoParent++
    } else if (!(parent instanceof PathCellObject)) {
        countParentNotCell++
    } else {
        PathCellObject parentCell = (PathCellObject) parent
        def nucleusROI = parentCell.getNucleusROI()

        if (nucleusROI == null || nucleusROI.isEmpty()) {
            countNoNucROI++
        } else {
            try {
                if (nucleusROI.contains(spotCentroidX, spotCentroidY)) {
                    isInside = true
                    locationValue = valueInside
                } else {
                    countOutside++
                }
            } catch (Exception e) {
                 println "Warning: Error during contains check for nucleus $nucleusROI and spot $spot : $e"
            }
        }
    }

    // *** Re-classify based on the final isInside flag ***
    if (isInside) {
        spot.setPathClass(insideNucClassCh1) // Assign "Ch1 Inside Nucleus" class
        countInside++
    } else {
        spot.setPathClass(outsideNucClassCh1) // Assign "Ch1 Outside Nucleus" class
        countErrorOrOutside++ // Increment for any case resulting in 'Outside' classification
    }
    // ***************************************************

    // *** Add the location measurement ***
    spot.getMeasurementList().addMeasurement(locationMeasurementNameCh1, locationValue)
    // **********************************
}
// --------------------

// --- Finalize ---
println "\nProcessing complete for Channel 1 spots:"
println "- Classified as '$insideNucleusClassNameCh1' (Measurement = ${valueInside}): $countInside"
println "- Classified as '$outsideNucleusClassNameCh1' (Measurement = ${valueOutside}): $countErrorOrOutside" // Total outside/error
if (countNoParent > 0) println "  - Spots with No Parent Found: $countNoParent"
if (countParentNotCell > 0) println "  - Spots where Parent Not Cell: $countParentNotCell"
if (countNoNucROI > 0) println "  - Spots where Parent Cell Had No Nucleus ROI: $countNoNucROI"
if (countSpotROIError > 0) println "  - Spots skipped/classified Outside due to missing ROI: $countSpotROIError"


fireHierarchyUpdate() // Update display
println "Script finished. Channel 1 spot classifications and measurement '${locationMeasurementNameCh1}' have been updated."
// ---------------