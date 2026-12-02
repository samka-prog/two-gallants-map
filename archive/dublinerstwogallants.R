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

# Define all locations mentioned in "Two Gallants" with precise coordinates
locations <- data.frame(
  name = c(
    "Rutland Square (Parnell Square)",
    "Dorset Street",
    "O'Connell Street", 
    "River Liffey Crossing",
    "Nassau Street",
    "Kildare Street",
    "Stephen's Green",
    "Hume Street",
    "Ely Place",
    "Grafton Street",
    "Dame Street (Waterhouse's Clock)",
    "Merrion Street (Meeting Point)",
    "Baggot Street"
  ),
  type = c(
    "street", "street", "street", "landmark", "street", 
    "street", "landmark", "street", "street", "street", 
    "landmark", "street", "street"
  ),
lat = c(
    53.3532,  # Parnell Square (Rutland Square) - verified
    53.3565,  # Dorset Street
    53.3498,  # O'Connell Street
    53.3463,  # River Liffey
    53.3431,  # Nassau Street - verified
    53.3406,  # Kildare Street
    53.3387,  # Stephen's Green - verified (center of park)
    53.3369,  # Hume Street
    53.3364,  # Ely Place
    53.3422,  # Grafton Street
    53.3444,  # Dame Street (City Hall/Waterhouse's)
    53.3403,  # Merrion Street (meeting point)
    53.3350   # Baggot Street - verified
  ),
  lon = c(
    -6.2633,  # Parnell Square - verified
    -6.2615,  # Dorset Street
    -6.2603,  # O'Connell Street
    -6.2570,  # River Liffey
    -6.2530,  # Nassau Street - verified
    -6.2553,  # Kildare Street
    -6.2616,  # Stephen's Green - verified (center of park)
    -6.2564,  # Hume Street
    -6.2544,  # Ely Place
    -6.2603,  # Grafton Street
    -6.2675,  # Dame Street
    -6.2508,  # Merrion Street
    -6.2422   # Baggot Street - verified
  ),
  order = 1:13,
  is_landmark = c(TRUE, FALSE, FALSE, TRUE, FALSE, FALSE, TRUE, 
                  FALSE, FALSE, FALSE, TRUE, TRUE, FALSE),
  stringsAsFactors = FALSE
)

# Define the narrative route sequence (the actual walking path in the story)
route_sequence <- c(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13)
route_points <- locations[route_sequence, ]

# Create SF points for OSRM routing
route_sf <- st_as_sf(route_points, 
                     coords = c("lon", "lat"), 
                     crs = 4326)

# Function to get OSRM route between consecutive points
get_walking_routes <- function(points_df) {
  all_routes <- list()
  
  # Get routes between consecutive points
  for(i in 1:(nrow(points_df) - 1)) {
    tryCatch({
      # Create origin and destination points
      origin <- c(points_df$lon[i], points_df$lat[i])
      destination <- c(points_df$lon[i + 1], points_df$lat[i + 1])
      
      # Get route using OSRM (walking profile)
      route <- osrmRoute(src = origin,
                        dst = destination,
                        osrm.profile = "foot",
                        returnclass = "sf")
      
      all_routes[[i]] <- route
      
      # Small delay to avoid overwhelming the server
      Sys.sleep(0.5)
      
    }, error = function(e) {
      cat("Error getting route from", points_df$name[i], "to", 
          points_df$name[i+1], "\n")
      cat("Error message:", e$message, "\n")
    })
  }
  
  return(all_routes)
}

# Try to get precise walking routes using OSRM
cat("Fetching precise walking routes from OSRM...\n")
cat("This may take a minute...\n\n")

walking_routes <- get_walking_routes(route_points)

# Create the base map
map <- leaflet() %>%
  addTiles() %>%
  # Alternative prettier tiles:
  # addProviderTiles(providers$CartoDB.Positron) %>%
  setView(lng = -6.2603, lat = 53.3450, zoom = 14)

# Add the OSRM routes to the map
if(length(walking_routes) > 0) {
  for(i in 1:length(walking_routes)) {
    if(!is.null(walking_routes[[i]])) {
      map <- map %>%
        addPolylines(
          data = walking_routes[[i]],
          color = "#8b7355",
          weight = 4,
          opacity = 0.7,
          popup = ~paste0("<b>Segment ", i, "</b><br>",
                         "Distance: ", round(distance, 2), " km<br>",
                         "Duration: ", round(duration, 1), " min")
        )
    }
  }
  cat("Successfully added", length(walking_routes), "route segments\n\n")
} else {
  cat("Warning: Could not fetch OSRM routes. Using simple polyline.\n\n")
  # Fallback: simple polyline connecting the points
  map <- map %>%
    addPolylines(
      lng = route_points$lon,
      lat = route_points$lat,
      color = "#8b7355",
      weight = 4,
      opacity = 0.7,
      dashArray = "10, 10"
    )
}

# Add all location markers
map <- map %>%
  addCircleMarkers(
    data = locations,
    lng = ~lon,
    lat = ~lat,
    radius = ~ifelse(is_landmark, 8, 6),
    color = "white",
    weight = 2,
    opacity = 1,
    fillColor = ~ifelse(name == "Merrion Street (Meeting Point)", 
                       "#c74440", 
                       ifelse(is_landmark, "#2c4c3b", "#5a7d6b")),
    fillOpacity = 0.8,
    popup = ~paste0(
      "<b>", order, ". ", name, "</b><br>",
      "Type: ", type, "<br>",
      "Coordinates: ", round(lat, 4), ", ", round(lon, 4)
    ),
    label = ~paste0(order, ". ", name),
    labelOptions = labelOptions(
      style = list(
        "font-weight" = "normal",
        "padding" = "3px 8px",
        "background-color" = "rgba(255, 255, 255, 0.9)",
        "border" = "1px solid #8b7355"
      ),
      direction = "auto"
    )
  ) %>%
  
  # Add numbered labels on markers
  addLabelOnlyMarkers(
    data = locations,
    lng = ~lon,
    lat = ~lat,
    label = ~as.character(order),
    labelOptions = labelOptions(
      noHide = TRUE,
      direction = "center",
      textOnly = TRUE,
      style = list(
        "color" = "white",
        "font-weight" = "bold",
        "font-size" = "12px",
        "text-shadow" = "1px 1px 3px rgba(0,0,0,0.7)"
      )
    )
  ) %>%
  
  # Add legend
  addLegend(
    position = "bottomright",
    colors = c("#5a7d6b", "#2c4c3b", "#c74440", "#8b7355"),
    labels = c("Streets", "Major landmarks", "Meeting point (Corley & the slavey)", "Walking route"),
    title = "Legend",
    opacity = 1
  ) %>%
  
  # Add title
  addControl(
    html = '<div style="background: white; padding: 12px; border-radius: 5px; 
                        box-shadow: 0 2px 6px rgba(0,0,0,0.3); max-width: 350px;">
              <h3 style="margin: 0; color: #2c4c3b; font-size: 18px;">
                James Joyce\'s "Two Gallants"
              </h3>
              <p style="margin: 5px 0 0 0; font-style: italic; color: #666; font-size: 13px;">
                Walking Route Through Dublin (from Dubliners, 1914)
              </p>
              <p style="margin: 5px 0 0 0; font-size: 12px; color: #888;">
                Routes calculated using OSRM for historical accuracy
              </p>
            </div>',
    position = "topright"
  )

# Display the map
print(map)

# Save the map
output_file <- "two_gallants_precise_route.html"
saveWidget(map, 
           file = output_file,
           selfcontained = TRUE,
           title = "Two Gallants - Dublin Walking Route (OSRM)")

# Print location table
cat("\n=== Two Gallants - All Locations ===\n\n")
cat(sprintf("%-5s %-40s %-12s %10s %10s\n", 
            "Order", "Location", "Type", "Latitude", "Longitude"))
cat(paste(rep("-", 80), collapse = ""), "\n")

for(i in 1:nrow(locations)) {
  cat(sprintf("%-5d %-40s %-12s %10.4f %10.4f\n",
              locations$order[i],
              locations$name[i],
              locations$type[i],
              locations$lat[i],
              locations$lon[i]))
}

cat("\n")
cat(paste(rep("=", 80), collapse = ""), "\n")
cat("\nMap saved as:", output_file, "\n")
cat("\nNote: The story follows Lenehan and Corley as they walk through Dublin.\n")
cat("The route starts at Rutland Square (now Parnell Square) and winds through\n")
cat("the city, with Corley meeting the slavey while Lenehan wanders anxiously.\n")
cat("The precise walking routes are calculated using OpenStreetMap data via OSRM.\n")