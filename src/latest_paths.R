# ==============================================================================
# James Joyce's "Two Gallants" - Advanced Story Mapping Route Code
# Designed for dynamic timeline routes, geometry offsetting, and custom pins
# ==============================================================================

# 1. Install & Load Required Packages
required_packages <- c("leaflet", "htmlwidgets", "osrm", "sf", "dplyr", "tidyr", "scales", "readr")
new_packages <- required_packages[!(required_packages %in% installed.packages()[,"Package"])]
if(length(new_packages)) install.packages(new_packages)

library(leaflet)
library(htmlwidgets)
library(osrm)
library(sf)
library(dplyr)
library(tidyr)
library(scales)
library(readr)

# 2. Load and Preprocess Dataset
setwd("~/Documents/study/project/mapvis")

# Read verbatim from your specified data source
df <- read.csv("archive/locations_two_gal_add.csv", stringsAsFactors = FALSE)

# Clean column names explicitly to snake_case variables for the script
colnames(df) <- c("Numeration", "Visited_or_Mentioned", "Person", "Text_Excerpt", 
                  "Point_of_Mentioning_Comment", "Coordinates", "Type_of_Place", "Literary_Analysis")

# Clean coordinates column into numeric latitude and longitude
df <- df %>%
  separate(Coordinates, into = c("lon", "lat"), sep = ",", convert = TRUE) %>%
  arrange(Numeration)

# Establish uniform normalized timeline domain (0 to 1) for gradient interpolation
max_num <- max(df$Numeration, na.rm = TRUE)
min_num <- min(df$Numeration, na.rm = TRUE)
df <- df %>% mutate(timeline_pos = (Numeration - min_num) / (max_num - min_num))

# 3. Define Character Color Mapping Functions
get_char_color <- function(character_name, position) {
  if (is.na(character_name)) return("#333333")
  
  # Corley: Light Yellow to Dark Brown
  if (grepl("Corley", character_name) && !grepl("Lenehan", character_name) && !grepl("Lady", character_name)) {
    return(colorRampPalette(c("#FFF275", "#4A2C00"))(100)[max(1, round(position * 100))])
  }
  # Lenehan: Light Grey to Intense Grey
  if (grepl("Lenehan", character_name) && !grepl("Corley", character_name)) {
    return(colorRampPalette(c("#E0E0E0", "#222222"))(100)[max(1, round(position * 100))])
  }
  # Lady: Light Blue to Deep Blue
  if (grepl("Lady", character_name)) {
    return(colorRampPalette(c("#A2C2E8", "#0B3C5D"))(100)[max(1, round(position * 100))])
  }
  # Defaults or Mixed states (e.g. together groups) matching specific timelines
  if (grepl("Corley and Lenehan", character_name)) {
    return(colorRampPalette(c("#F3A738", "#5C3D11"))(100)[max(1, round(position * 100))])
  }
  return("#777777")
}

# 4. Separate & Offset Paths for Parallel Rendering when together
apply_offset <- function(df_input, character_role) {
  offset_lat <- 0
  offset_lon <- 0
  
  if (character_role == "Lenehan") {
    offset_lat <- 0.00008
    offset_lon <- -0.00008
  } else if (character_role == "Lady") {
    offset_lat <- -0.00008
    offset_lon <- 0.00008
  } # Corley remains at 0 anchor offset
  
  df_input %>%
    mutate(lat = lat + offset_lat, lon = lon + offset_lon)
}

# 5. Extract Chronological Active Sub-tables per Active Character Entity
extract_character_timeline <- function(dataset, pattern) {
  dataset %>% 
    filter(grepl(pattern, Person)) %>%
    mutate(CharacterUnit = pattern)
}

corley_timeline <- extract_character_timeline(df, "Corley") %>% apply_offset("Corley")
lenehan_timeline <- extract_character_timeline(df, "Lenehan") %>% apply_offset("Lenehan")
lady_timeline    <- extract_character_timeline(df, "Lady")    %>% apply_offset("Lady")

# Combine active characters for structured processing loops
all_timelines <- list(Corley = corley_timeline, Lenehan = lenehan_timeline, Lady = lady_timeline)

# 6. Initialize the Base Leaflet Canvas
map <- leaflet() %>%
  addProviderTiles(providers$CartoDB.Positron) %>%
  setView(lng = -6.2603, lat = 53.3450, zoom = 14)

# 7. Core Map Generator Pipeline loop
for (char_name in names(all_timelines)) {
  char_df <- all_timelines[[char_name]]
  if (nrow(char_df) == 0) next
  
  # Process segments chronologically for Route Construction
  visited_points <- char_df %>% filter(Visited_or_Mentioned == "Visited")
  
  if (nrow(visited_points) > 1) {
    for (i in 1:(nrow(visited_points) - 1)) {
      p1 <- visited_points[i, ]
      p2 <- visited_points[i + 1, ]
      
      # Determine dynamic timeline color for current window segment
      seg_color <- get_char_color(char_name, p2$timeline_pos)
      
      tryCatch({
        # Calculate walking route geometries via real OSRM network engine
        route <- osrmRoute(src = c(p1$lon, p1$lat), 
                           dst = c(p2$lon, p2$lat), 
                           osrm.profile = "foot", 
                           returnclass = "sf")
        
        map <- map %>%
          addPolylines(data = route,
                       color = seg_color,
                       weight = 4,
                       opacity = 0.85,
                       group = char_name,
                       popup = paste0("<b>Character:</b> ", char_name, "<br>",
                                      "<b>From:</b> ", p1$Point_of_Mentioning_Comment, "<br>",
                                      "<b>To:</b> ", p2$Point_of_Mentioning_Comment))
      }, error = function(e) {
        # Fallback to precise straight line path if OSRM endpoint limits out
        map <- map %>%
          addPolylines(lng = c(p1$lon, p2$lon),
                       lat = c(p1$lat, p2$lat),
                       color = seg_color,
                       weight = 3,
                       dashArray = "5, 5",
                       opacity = 0.7,
                       group = char_name)
      })
      Sys.sleep(0.1) # Soft rate limiting protection
    }
  }
  
  # Render Markers loop
  for (j in 1:nrow(char_df)) {
    row_node <- char_df[j, ]
    marker_color <- get_char_color(char_name, row_node$timeline_pos)
    
    popup_text <- paste0("<b>Sequence #</b> ", row_node$Numeration, "<br>",
                         "<b>Context (", row_node$Person, "):</b> ", row_node$Text_Excerpt, "<br>",
                         "<b>Analysis:</b> ", row_node$Literary_Analysis)
    
    if (row_node$Visited_or_Mentioned == "Visited") {
      # Visited points inherit structural colored circle profiles 
      map <- map %>%
        addCircleMarkers(lng = row_node$lon, lat = row_node$lat,
                         radius = 6,
                         fillColor = marker_color,
                         color = "#FFFFFF",
                         weight = 1.5,
                         fillOpacity = 0.9,
                         group = char_name,
                         popup = popup_text,
                         label = paste0(row_node$Numeration, ": Visited"))
    } else {
      # Mentioned points get plotted using Teardrop Pin systems without map routing paths
      pin_icon <- makeAwesomeIcon(icon = "info-sign", 
                                  markerColor = "white", 
                                  iconColor = marker_color, 
                                  library = "glyphicon")
      
      map <- map %>%
        addAwesomeMarkers(lng = row_node$lon, lat = row_node$lat,
                          icon = pin_icon,
                          group = char_name,
                          popup = popup_text,
                          label = paste0(row_node$Numeration, ": Mentioned Point"))
    }
  }
}

# 8. Interactive Map Legend Configuration Dashboard Layer Additions
map <- map %>%
  addLegend(position = "bottomright",
            colors = c("#FFF275", "#4A2C00", "#E0E0E0", "#222222", "#0B3C5D"),
            labels = c("Corley (Start Phase)", "Corley (End Phase)", 
                       "Lenehan (Early Phase)", "Lenehan (Late Phase)", "The Lady Path"),
            title = "Timeline Tracks & Chronology",
            opacity = 0.9) %>%
  addControl(html = '<div style="background: white; padding: 10px; border-radius: 4px; box-shadow: 0 1px 3px rgba(0,0,0,0.2);">
                      <h4 style="margin:0 0 5px 0;">Mapping Key</h4>
                      <div>● Circle: Visited Node</div>
                      <div>📍 Teardrop Pin: Mentioned Node</div>
                     </div>', 
             position = "bottomleft")

# Display complete generated structural object map canvas
print(map)

# Save standalone widgets out for native browser access 
saveWidget(map, file = "outputs/two_gallants_dynamic_timeline.html", selfcontained = TRUE)
cat("Process complete! Open 'outputs/two_gallants_dynamic_timeline.html' to review your results.\n")