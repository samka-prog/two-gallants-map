# Two Gallants - Dublin Walking Route Map with OSRM Routing
# Install required packages if needed:
# install.packages("leaflet")
# install.packages("htmlwidgets")
# install.packages("osrm")
# install.packages("sf")

library(leaflet)
library(htmlwidgets)
library(osrm)
library(sf)

# --- 1. CHRONOLOGICAL WALKING ROUTE DATA ---
# This data frame follows the exact physical path walked in the text.
locations <- data.frame(
  name = c(
    "1. Rutland Square (Parnell Square)",
    "2. O'Connell Street", 
    "3. O'Connell Bridge (Liffey Crossing)",
    "4. Westmoreland Street",
    "5. Nassau Street",
    "6. Kildare Street",
    "7. Stephen's Green (Tram Stop)",
    "8. Grafton Street",
    "9. South Great George's Street",
    "10. Dame Street",
    "11. Upper Merrion Street (Meeting Point)",
    "12. Baggot Street",
    "13. Hume Street",
    "14. Ely Place (The Final Stop)"
  ),
  type = c(
    "landmark", "street", "landmark", "street", "street", 
    "street", "landmark", "street", "street", "street", 
    "landmark", "street", "street", "landmark"
  ),
  lat = c(53.3536, 53.3498, 53.3468, 53.3455, 53.3429, 53.3411, 53.3392, 53.3422, 53.3418, 53.3438, 53.3395, 53.3338, 53.3369, 53.3364),
  lon = c(-6.2642, -6.2603, -6.2591, -6.2588, -6.2575, -6.2547, -6.2568, -6.2603, -6.2652, -6.2635, -6.2515, -6.2467, -6.2564, -6.2544),
  order = 1:14,
  is_landmark = c(TRUE, FALSE, TRUE, FALSE, FALSE, FALSE, TRUE, FALSE, FALSE, FALSE, TRUE, FALSE, FALSE, TRUE),
  stringsAsFactors = FALSE
)

# --- 2. CONTEXTUAL OVERLAY DATA ---
# Places mentioned in dialogue or memory, not physically visited on screen.
overlay_context <- data.frame(
  name = c("Dorset Street (Memory)", "Waterhouse's Clock (Dialogue)", "Kildare Street Club (Audio Cue)"),
  lat = c(53.3565, 53.3438, 53.3415),
  lon = c(-6.2615, -6.2635, -6.2548),
  desc = c(
    "Where Lenehan spent the afternoon drinking and talking before meeting Corley.",
    "The clock at 25 Dame St where Corley used to meet a 'fine tart' in his reminiscent story.",
    "Where the weary harpist plays 'Silent, O Moyle' to the street—a key symbolic scene."
  ),
  stringsAsFactors = FALSE
)

# Create SF points for OSRM routing[cite: 1]
route_sf <- st_as_sf(locations, coords = c("lon", "lat"), crs = 4326) #[cite: 1]

# Function to get OSRM route between consecutive points[cite: 1]
get_walking_routes <- function(points_df) { #[cite: 1]
  all_routes <- list() #[cite: 1]
  
  for(i in 1:(nrow(points_df) - 1)) { #[cite: 1]
    tryCatch({ #[cite: 1]
      origin <- c(points_df$lon[i], points_df$lat[i]) #[cite: 1]
      destination <- c(points_df$lon[i + 1], points_df$lat[i + 1]) #[cite: 1]
      
      route <- osrmRoute(src = origin, dst = destination, osrm.profile = "foot", returnclass = "sf") #[cite: 1]
      all_routes[[i]] <- route #[cite: 1]
      Sys.sleep(0.3) # Avoid API spam #[cite: 1]
      
    }, error = function(e) { #[cite: 1]
      cat("Error getting route segment", i, "\n") #[cite: 1]
    })
  }
  return(all_routes) #[cite: 1]
}

cat("Fetching precise chronological walking routes from OSRM...\n") #[cite: 1]
walking_routes <- get_walking_routes(locations) #[cite: 1]

## --- 3. LEAFLET MAP GENERATION ---
map <- leaflet() %>%
  addTiles(group = "Standard Map") %>%
  addProviderTiles(providers$CartoDB.Positron, group = "Clean Map View") %>%
  setView(lng = -6.2580, lat = 53.3450, zoom = 14)

# Create a color progression palette from white to blue
num_segments <- length(walking_routes)
route_colors <- colorRampPalette(c("#FFFFFF", "#002080", "#0000FF"))(num_segments)
# Note: Added a dark blue middle step (#002080) so the line remains 
# clearly visible against light background tiles as it transitions.

# Draw the OSRM generated walking path with color progression
# Draw the OSRM generated walking path
num_segments <- length(walking_routes)

# A muted, less saturated progression: Chalk White -> Soft Muted Slate -> Steel Blue
route_colors <- colorRampPalette(c("#F5F5F7", "#90A4AE", "#455A64", "#206095"))(num_segments)

if(num_segments > 0) {
  for(i in 1:num_segments) {
    if(!is.null(walking_routes[[i]])) {
      map <- map %>%
        addPolylines(
          data = walking_routes[[i]],
          color = route_colors[i],      # Smooth, desaturated gradient step
          weight = 4.5,                  
          opacity = 0.85, 
          group = "Walking Route Path",
          popup = ~paste0("<b>Segment ", i, "</b><br>Distance: ", round(distance, 2), " km")
        )
    }
  }
}
# Add main chronological route markers[cite: 1]
map <- map %>%
  addCircleMarkers(
    data = locations, lng = ~lon, lat = ~lat,
    radius = ~ifelse(is_landmark, 8, 5), color = "white", weight = 1.5, opacity = 1, #[cite: 1]
    fillColor = ~ifelse(order == 14, "#c74440", "#2c4c3b"), fillOpacity = 0.8, #[cite: 1]
    label = ~name, group = "Chronological Route", #[cite: 1]
    popup = ~paste0("<b>", name, "</b><br>Sequence Stop: ", order) #[cite: 1]
  ) %>%
  addLabelOnlyMarkers(
    data = locations, lng = ~lon, lat = ~lat, label = ~as.character(order), group = "Chronological Route", #[cite: 1]
    labelOptions = labelOptions(noHide = TRUE, direction = "center", textOnly = TRUE,
                                style = list("color" = "white", "font-weight" = "bold", "font-size" = "10px")) #[cite: 1]
  )

# Add Separate Dialogue Overlay Layer
map <- map %>%
  addMarkers(
    data = overlay_context, lng = ~lon, lat = ~lat,
    group = "Dialogue & Memory Overlay",
    popup = ~paste0("<b>", name, "</b><br>", desc)
  )

# Layer Controls & Legend[cite: 1]
map <- map %>%
  addLayersControl(
    baseGroups = c("Clean Map View", "Standard Map"),
    overlayGroups = c("Walking Route Path", "Chronological Route", "Dialogue & Memory Overlay"),
    options = layersControlOptions(collapsed = FALSE)
  ) %>%
  addLegend( #[cite: 1]
    position = "bottomright", #[cite: 1]
    colors = c("#2c4c3b", "#c74440", "#8b7355", "blue"), #[cite: 1]
    labels = c("Route Locations", "The Final Stop (Ely Place)", "OSRM Walking Path", "Dialogue/Memory Marker"), #[cite: 1]
    title = "Two Gallants Map Legend", opacity = 0.9 #[cite: 1]
  ) %>%
  addControl( #[cite: 1]
    html = '<div style="background: white; padding: 10px; border-radius: 5px; box-shadow: 0 2px 5px rgba(0,0,0,0.2);">
              <h4 style="margin: 0; color: #2c4c3b;">James Joyce\'s "Two Gallants"</h4>
              <p style="margin: 3px 0 0 0; font-size: 11px; color: #555;">Chronological routing map revealing Dublin\'s geometric loop.</p>
            </div>', #[cite: 1]
    position = "topright" #[cite: 1]
  )

# Display & Save Widget[cite: 1]
print(map) #[cite: 1]
saveWidget(map, file = "two_gallants_precise_route.html", selfcontained = TRUE, title = "Two Gallants - Precise Route Map") #[cite: 1]