// Import necessary packages
import qupath.ext.biop.cellpose.Cellpose2D
import qupath.lib.analysis.features.ObjectMeasurements
import qupath.lib.objects.PathObjects
import qupath.lib.scripting.QP
import qupath.lib.objects.PathObject // For type hinting clarity
import qupath.lib.objects.classes.PathClass // For type hinting clarity
import qupath.lib.objects.PathCellObject // For creating final cells
import qupath.lib.roi.ROIs             // Needed for intersection check during cleanup
import java.util.ArrayList // Needed for storing detection list and converting Set
// NO JTS IMPORT - RELY ON DYNAMIC TYPING

// ---- Configuration ----
def nucleusClassName = "Nucleus"         // Temporary class for nucleus detections
def cytoplasmClassName = "Cytoplasm"     // Temporary class for cytoplasm detections
def cellClassName = "Cell"             // Final class for combined cells
def nucleusOverlapThreshold = 0.90     // Threshold for Nuc/Cyto pairing (e.g., 50%) - ADJUST AS NEEDED
def conflictOverlapThreshold = 0.20    // Threshold for removing complete cells overlapping nuc-only (e.g., 90%) - ADJUST AS NEEDED

def pathModel_cyto = 'cyto2'           // Cellpose model for cytoplasm
def pathModel_nuc = 'cyto2'            // Cellpose model for nucleus
def detectionPixelSize = 0.4           // Pixel size for Cellpose detection (microns/pixel) - Adjusted from log
// *** CRITICAL: Uncomment and set accurate diameters in pixels ***
def cytoDiameter = 30.0 // Replace with YOUR measured average cytoplasm diameter - Adjusted from log
def nucDiameter = 20.0  // Replace with YOUR measured average nucleus diameter - Adjusted from log
// ***********************************************************
def removeAllIntermediateObjects = true // Set to false to see unmatched objects for debugging

// Detection Channels (MUST match your image channels)
def cytoChannel = "CellMask"
def nucChannel = "DAPI"
// ---------------------

// ---- Setup ----
setChannelNames(
    'AF647',
    'AF555',
    'CellMask',
    'DAPI'
) // Ensure these names are correct for YOUR image

def imageData = getCurrentImageData()
def server = getCurrentServer()
if (imageData == null) { print "No image open!"; return }
def hierarchy = imageData.getHierarchy()
def cal = server.getPixelCalibration()
double pixelWidth = cal.getPixelWidthMicrons()
double pixelHeight = cal.getPixelHeightMicrons()
if (Double.isNaN(pixelWidth) || pixelWidth <= 0) pixelWidth = 1.0;
if (Double.isNaN(pixelHeight) || pixelHeight <= 0) pixelHeight = 1.0;
double pixelArea = pixelWidth * pixelHeight;
println "Using pixel area for µm^2 conversion: $pixelArea"
def downsample = 1.0

// ---- Ensure PathClasses Exist ----
println "Ensuring PathClasses exist..."
PathClass cytoplasmPathClass = QP.getPathClass(cytoplasmClassName)
PathClass nucleusPathClass = QP.getPathClass(nucleusClassName)
PathClass cellPathClass = QP.getPathClass(cellClassName)
if (cytoplasmPathClass == null) { print "ERROR: PathClass '$cytoplasmClassName' does not exist! Please create it manually or ensure it's defined in the project."; return }
if (nucleusPathClass == null) { print "ERROR: PathClass '$nucleusClassName' does not exist! Please create it manually or ensure it's defined in the project."; return }
if (cellPathClass == null) { print "ERROR: PathClass '$cellClassName' does not exist! Please create it manually or ensure it's defined in the project."; return }
println "PathClasses confirmed."

// ---- Annotation Region ----
def selectedObjectsSet = getSelectedObjects()
boolean processWholeImage = selectedObjectsSet.isEmpty()
List<PathObject> annotationsToProcess
PathObject roiAnnotation = null // For cleanup logic

if (processWholeImage) {
    println "No annotation selected, processing whole image."
    roiAnnotation = createFullImageAnnotation(true)
    if (roiAnnotation == null) { print "Failed to create full image annotation!"; return }
    annotationsToProcess = new ArrayList<>([roiAnnotation])
} else {
    println "Processing within ${selectedObjectsSet.size()} selected annotation(s)."
    annotationsToProcess = new ArrayList<>(selectedObjectsSet)
    if (annotationsToProcess.size() == 1) { roiAnnotation = annotationsToProcess[0] }
}
// --------------------------

// ---- Clear Existing Detections in Region ----
println "Removing existing *detection* objects within the target region(s)..."
def allExistingDetections = getDetectionObjects()
def detectionsToRemove = []
if (!allExistingDetections.isEmpty()) {
    annotationsToProcess.each { parentAnnotation ->
        def targetROI = parentAnnotation.getROI()
        if (targetROI == null) return
        def intersectingDetections = allExistingDetections.findAll { det ->
            def detROI = det.getROI()
            if (detROI == null) return false
            try {
                def intersection = ROIs.intersect(targetROI, detROI)
                return intersection != null && intersection.getArea() > 0
            } catch (Exception e) { return false }
        }
        detectionsToRemove.addAll(intersectingDetections)
    }
    detectionsToRemove = detectionsToRemove.unique()
}
if (!detectionsToRemove.isEmpty()) {
    removeObjects(detectionsToRemove, true)
    println "Removed ${detectionsToRemove.size()} existing detections."
} else {
    println "No existing detections found in the target region(s) to remove."
}
// ---------------------------------

// ---- Cellpose Builders ----
def cellpose_cyto = Cellpose2D.builder(pathModel_cyto)
        .channels(cytoChannel)
        .pixelSize(detectionPixelSize)
        .diameter(cytoDiameter ?: 0) // Use diameter or auto (0)
        .measureShape()
        .measureIntensity()
        .build()
def cellpose_nuc = Cellpose2D.builder(pathModel_nuc)
        .channels(nucChannel)
        .pixelSize(detectionPixelSize)
        .diameter(nucDiameter ?: 0) // Use diameter or auto (0)
        .measureShape()
        .measureIntensity()
        .build()
println "Cellpose builders configured."
// -------------------------

// ---- Step 1 & 2: Detect, Store Info, Clear ----
println "--- Detecting Cytoplasms ---"
cellpose_cyto.detectObjects(imageData, annotationsToProcess)
def detectedCytoplasms = getDetectionObjects()
List cytoROIs = detectedCytoplasms.collect { it.getROI() }
List<Map<String, Double>> cytoMeasurements = detectedCytoplasms.collect { det -> /* ... measurement extraction ... */
    def map = [:]; det.getMeasurementList().getMeasurementNames().each{ name -> def val = det.getMeasurementList().getMeasurementValue(name); if (val instanceof Number) map[name]=val.toDouble() }; return map }
println "Stored information for ${cytoROIs.size()} potential cytoplasms."
clearDetections()

println "--- Detecting Nuclei ---"
cellpose_nuc.detectObjects(imageData, annotationsToProcess)
def detectedNuclei = getDetectionObjects()
List nucROIs = detectedNuclei.collect { it.getROI() }
List<Map<String, Double>> nucMeasurements = detectedNuclei.collect { det -> /* ... measurement extraction ... */
    def map = [:]; det.getMeasurementList().getMeasurementNames().each{ name -> def val = det.getMeasurementList().getMeasurementValue(name); if (val instanceof Number) map[name]=val.toDouble() }; return map }
println "Stored information for ${nucROIs.size()} potential nuclei."
clearDetections()

// ---- Step 3 & 4: Rebuild Objects and Add to Hierarchy ----
println "--- Rebuilding temporary objects for matching ---"
List<PathObject> cytoList = []
List<PathObject> nucsList = []
for (int i = 0; i < cytoROIs.size(); i++) { /* ... rebuild cyto ... */
    PathObject cyto = PathObjects.createAnnotationObject(cytoROIs[i], cytoplasmPathClass); cytoMeasurements[i].each { name, value -> cyto.getMeasurementList().addMeasurement(name, value) }; cytoList.add(cyto) }
println "Rebuilt ${cytoList.size()} temporary cytoplasm objects."
for (int i = 0; i < nucROIs.size(); i++) { /* ... rebuild nucleus ... */
    PathObject nuc = PathObjects.createAnnotationObject(nucROIs[i], nucleusPathClass); nucMeasurements[i].each { name, value -> nuc.getMeasurementList().addMeasurement(name, value) }; nucsList.add(nuc) }
println "Rebuilt ${nucsList.size()} temporary nucleus objects."
if (!cytoList.isEmpty() || !nucsList.isEmpty()) {
    println "Adding temporary objects to hierarchy for matching..."
    addObjects(cytoList + nucsList)
} else { println "No objects were detected in either run. Exiting."; return }

// ---- Step 5: Combine Nuclei and Cytoplasms (Overlap Only, with Fallback) ----
println "--- Combining nuclei and cytoplasms (Overlap >= ${nucleusOverlapThreshold*100}%) ---"
println "--- Unmatched nuclei will use nucleus boundary as cell boundary ---"
println "Using ${cytoList.size()} cytoplasms and ${nucsList.size()} nuclei."
if (nucsList.isEmpty()){ print "No nucleus objects available for combination after rebuild. Exiting."; return }

def initialCellsToAdd = [] // Store ALL potential cells first
def usedRebuiltCytoplasms = [] as Set<PathObject>
def usedRebuiltNuclei = [] as Set<PathObject>
int nucleiProcessed = 0
int geometryErrors = 0
int unmatchedNucleiCount = 0

nucsList.each { nucleus -> // Iterate over temporary nuclei
    nucleiProcessed++
    if (nucleiProcessed % 500 == 0) { print "\nProcessing nucleus ${nucleiProcessed} / ${nucsList.size()}" }

    def nucleusROI = nucleus.getROI()
    def nucleusGeom = null
    try { nucleusGeom = nucleusROI.getGeometry(); if (nucleusGeom == null) { geometryErrors++; return } }
    catch (Exception e) { if (geometryErrors < 10) println "..."; geometryErrors++; return }

    def nucleusAreaPixels = 0.0
    try { nucleusAreaPixels = nucleusGeom.getArea() }
    catch (Exception e) { if (geometryErrors < 10) println "..."; geometryErrors++; return }
    if (nucleusAreaPixels == 0) return

    PathObject bestMatchCyto = null
    double maxIntersectionAreaPixels = -1.0

    if (!cytoList.isEmpty()) {
        cytoList.each { cyto -> // Iterate over temporary cytos
            if (usedRebuiltCytoplasms.contains(cyto)) return

            def cytoROI = cyto.getROI()
            def cytoGeom = null
             try { cytoGeom = cytoROI.getGeometry(); if (cytoGeom == null) { geometryErrors++; return } }
             catch (Exception e) { if (geometryErrors < 10) println "..."; geometryErrors++; return }

            try {
                if (nucleusGeom.intersects(cytoGeom)) {
                    def intersectionGeom = nucleusGeom.intersection(cytoGeom)
                    if (intersectionGeom != null && !intersectionGeom.isEmpty()) {
                         double intersectionAreaPixels = intersectionGeom.getArea()
                         if (intersectionAreaPixels > 0) {
                             def overlapRatio = intersectionAreaPixels / nucleusAreaPixels
                             if (overlapRatio >= nucleusOverlapThreshold) {
                                 // Removed centroid check here
                                 if (intersectionAreaPixels > maxIntersectionAreaPixels) {
                                     maxIntersectionAreaPixels = intersectionAreaPixels
                                     bestMatchCyto = cyto
                                 }
                             }
                         }
                    }
                }
            } catch (Exception e) {
                 if (geometryErrors < 10) println "Warning: Dynamic JTS intersection failed between $nucleusROI and $cytoROI. Error: $e"
                 geometryErrors++
            }
        } // End cyto loop
    } // End if cytoList not empty

    // --- Create Cell Object ---
    PathCellObject cell = null
    if (bestMatchCyto != null) {
        // --- Case 1: Found a matching cytoplasm ---
        usedRebuiltCytoplasms.add(bestMatchCyto)
        usedRebuiltNuclei.add(nucleus)
        cell = PathObjects.createCellObject(bestMatchCyto.getROI(), nucleusROI, cellPathClass) // Use cyto ROI

        // Copy Measurements from both
        def nucMeasurementsList = nucleus.getMeasurementList()
        nucMeasurementsList.getMeasurementNames().each { name -> def val = nucMeasurementsList.getMeasurementValue(name); if (val instanceof Number) cell.getMeasurementList().addMeasurement("Nucleus: " + name + " (px)", val.toDouble()) }
        cell.getMeasurementList().addMeasurement("Nucleus: Area µm^2", nucleusAreaPixels * pixelArea)

        def cytoMeasurementsList = bestMatchCyto.getMeasurementList()
        cytoMeasurementsList.getMeasurementNames().each { name -> def val = cytoMeasurementsList.getMeasurementValue(name); if (val instanceof Number) cell.getMeasurementList().addMeasurement("Cytoplasm: " + name + " (px)", val.toDouble()) }
        try { def cytoAreaPixels = bestMatchCyto.getROI().getGeometry().getArea(); cell.getMeasurementList().addMeasurement("Cytoplasm: Area µm^2", cytoAreaPixels * pixelArea) }
        catch (Exception e) { cell.getMeasurementList().addMeasurement("Cytoplasm: Area µm^2", bestMatchCyto.getROI().getArea() * pixelArea) } // Fallback

    } else {
        // --- Case 2: No matching cytoplasm found ---
        unmatchedNucleiCount++
        usedRebuiltNuclei.add(nucleus) // Mark nucleus as used (it becomes a cell)
        cell = PathObjects.createCellObject(nucleusROI, nucleusROI, cellPathClass) // Use NUCLEUS ROI for cell boundary

        // Copy Measurements from nucleus ONLY
        def nucMeasurementsList = nucleus.getMeasurementList()
        nucMeasurementsList.getMeasurementNames().each { name -> def val = nucMeasurementsList.getMeasurementValue(name); if (val instanceof Number) cell.getMeasurementList().addMeasurement("Nucleus: " + name + " (px)", val.toDouble()) }
        cell.getMeasurementList().addMeasurement("Nucleus: Area µm^2", nucleusAreaPixels * pixelArea)

        // Add placeholder/indicator for cytoplasm measurements
        cell.getMeasurementList().addMeasurement("Cytoplasm: Area µm^2", 0.0)
        cell.getMeasurementList().addMeasurement("Info: No Cytoplasm Detected", 1.0) // Flag

    } // --- End if/else for cell creation ---

    if (cell != null) {
        initialCellsToAdd.add(cell) // Add the created cell (either type) to the initial list
    }

} // End nucleus loop

if (geometryErrors > 0) { println "\nEncountered $geometryErrors errors related to geometry processing. Some objects may have been skipped." }
println "\nProcessed ${nucleiProcessed} nuclei. ${unmatchedNucleiCount} nuclei had no matching cytoplasm and used nucleus boundary."
println "Created ${initialCellsToAdd.size()} initial cell objects before filtering."

// ---- Step 5b: Filter Overlapping Cells using Intersection Area ----
println "--- Filtering complete cells overlapping nucleus-only cells (Conflict Overlap >= ${conflictOverlapThreshold*100}%) ---"
List<PathCellObject> nucOnlyCells = initialCellsToAdd.findAll { it.getMeasurementList().getMeasurementValue("Info: No Cytoplasm Detected") == 1.0 }
List<PathCellObject> completeCells = initialCellsToAdd.findAll { it.getMeasurementList().getMeasurementValue("Info: No Cytoplasm Detected") != 1.0 }
Set<PathCellObject> completeCellsToRemove = [] as Set

int removedOverlapCount = 0
int filterGeometryErrors = 0
if (!nucOnlyCells.isEmpty() && !completeCells.isEmpty()) {
    nucOnlyCells.each { nucOnlyCell ->
        def nucOnlyROI = nucOnlyCell.getROI() // This ROI is the nucleus boundary
        def nucOnlyGeom = null
        try { nucOnlyGeom = nucOnlyROI.getGeometry(); if (nucOnlyGeom == null) { filterGeometryErrors++; return } }
        catch (Exception e) { if (filterGeometryErrors < 10) println "..."; filterGeometryErrors++; return }

        def nucOnlyAreaPixels = 0.0
        try { nucOnlyAreaPixels = nucOnlyGeom.getArea() }
        catch (Exception e) { if (filterGeometryErrors < 10) println "..."; filterGeometryErrors++; return }
        if (nucOnlyAreaPixels == 0) return // Avoid division by zero

        completeCells.each { completeCell ->
            if (nucOnlyCell == completeCell || completeCellsToRemove.contains(completeCell)) return // Skip self or already marked

            def completeCellROI = completeCell.getROI() // This ROI is the cytoplasm boundary
            def completeGeom = null
            try { completeGeom = completeCellROI.getGeometry(); if (completeGeom == null) { filterGeometryErrors++; return } }
            catch (Exception e) { if (filterGeometryErrors < 10) println "..."; filterGeometryErrors++; return }

            // *** Check Intersection Area between Nuc-Only ROI and Complete Cell ROI ***
            try {
                if (nucOnlyGeom.intersects(completeGeom)) {
                    def intersectionGeom = nucOnlyGeom.intersection(completeGeom)
                    if (intersectionGeom != null && !intersectionGeom.isEmpty()) {
                        double intersectionAreaPixels = intersectionGeom.getArea()
                        // Check if intersection area exceeds threshold relative to nuc-only area
                        if ((intersectionAreaPixels / nucOnlyAreaPixels) >= conflictOverlapThreshold) { // Use the conflict threshold
                            completeCellsToRemove.add(completeCell)
                            removedOverlapCount++
                        }
                    }
                }
            } catch (Exception e) {
                 if (filterGeometryErrors < 10) println "Warning: JTS intersection failed during filtering between $nucOnlyROI and $completeCellROI. Error: $e"
                 filterGeometryErrors++
            }
            // **************************************************************************
        }
    }
}
if (filterGeometryErrors > 0) { println "Encountered $filterGeometryErrors geometry errors during filtering step."}
println "Marked ${removedOverlapCount} complete cells for removal due to overlap with nucleus-only cells."

// Create the final list to add
List<PathCellObject> finalCellsToAdd = nucOnlyCells + completeCells.findAll { !completeCellsToRemove.contains(it) }
// ---------------------------------------


// ---- Step 6: Add Final Cells & Remove Temporary Objects ----
println "\nAdding ${finalCellsToAdd.size()} final cell objects to the hierarchy."
if (!finalCellsToAdd.isEmpty()) {
    addObjects(finalCellsToAdd)
}

if (removeAllIntermediateObjects) {
    println "Removing ALL temporary rebuilt nucleus and cytoplasm objects..."
    def objectsToRemove = []
    if (cytoList != null) objectsToRemove.addAll(cytoList)
    if (nucsList != null) objectsToRemove.addAll(nucsList)
    if (!objectsToRemove.isEmpty()) { removeObjects(objectsToRemove, false) }
} else { /* ... code to remove only used objects ... */
    def toRemove = [];
    if (usedRebuiltNuclei != null) toRemove.addAll(usedRebuiltNuclei);
    if (usedRebuiltCytoplasms != null) toRemove.addAll(usedRebuiltCytoplasms)
    if (!toRemove.isEmpty()) { println "Removing ${toRemove.size()} temporary objects..."; removeObjects(toRemove, false) }
    def remainingNucs = (nucsList?.size() ?: 0) - (usedRebuiltNuclei?.size() ?: 0)
    def remainingCytos = (cytoList?.size() ?: 0) - (usedRebuiltCytoplasms?.size() ?: 0)
    println "Keeping ${remainingNucs} unmatched nuclei and ${remainingCytos} unmatched cytoplasms."
}

// ---- Clean up full image annotation if created ---
// *** CORRECTED CHECK ***
if (processWholeImage && roiAnnotation != null) {
     println "Removing temporary full image annotation."
     // Check if the object is still in the hierarchy by trying to retrieve it by its unique ID
     def checkExists = hierarchy.getObjectByUID(roiAnnotation.getUniqueID())
     if (checkExists != null) {
         removeObject(roiAnnotation, true)
     } else {
         println "Note: Temporary full image annotation already removed or not found."
     }
}
// ***********************

// ---- Finalize ----
fireHierarchyUpdate()
println 'Script finished!'