'use strict';

const div_no_base = document.getElementById('no-base');

const map = L.map('map', {
	editable: true,
    layers: [],
    wheelPxPerZoomLevel: 240,
	contextmenu: true,
	contextmenuItems: [
	{
	    text: 'Center map here',
	    callback: (e) => map.panTo(e.latlng),
	},
	'-',
	{
	    text: 'Reload Page',
	    callback: () => {location.reload();},
	},
	]
})

const layers_control = L.control.layers([], {}, {position: 'topright'}).addTo(map);

L.control.scale().addTo(map);

L.control.measure({position: 'topleft'}).addTo(map);

L.control.locate({
	follow: true,
}).addTo(map);

function map_changed()
{
    const p = map.getCenter();
    python.map_changed(map.getZoom(), p.lat, p.lng);
}

const control_elevation = L.control.elevation({
	position:"bottomright",
	theme: "red-theme",
	collapsed: true,
	margins: {
    	top: 10,
    	right: 25,
    	bottom: 25,
    	left: 50
	},
	detached: false,
})
.addTo(map);

const filelayer_style = {color: '#ee0033', opacity: 0.6, weight: 3, clickable: false};

L.Control.FileLayerLoad.LABEL = 'gpx';

var control_filelayer = L.Control.fileLayerLoad({
    fileSizeLimit: 1024 * 1024 * 10,
	fitBounds: true,
	layerOptions: {
		style: filelayer_style,
		onEachFeature: control_elevation.addData.bind(control_elevation),
		pointToLayer: function (data, latlng) {
			return L.circleMarker(latlng, {style: filelayer_style});
		}
	},
}).addTo(map);

/**
 * Truncates value based on number of decimals
 *
 * @param {number} num - The input value.
 * @param {number} len - The number of decimals.
 * @return {number} The truncated vale.
 */
function round_prec(num, len) {
    return Math.round(num * (Math.pow(10, len))) / (Math.pow(10, len));
}

/**
 * Calculates overall length of a MultiLineString
 *
 * @param {Object} layer - The MultiLineString layer.
 * @return {number} The length im meters.
 */
function get_path_length(layer)
{
    const latlngs = layer._defaultShape ? layer._defaultShape() : layer.getLatLngs();
    if (latlngs.length < 2)
    	return 0;
	let len = 0;
    for (var i = 0; i < latlngs.length - 1; i++)
    {
        len += latlngs[i].distanceTo(latlngs[i + 1]);
    }
    return len;
}

let current_file_layer;

control_filelayer.loader.on('data:loading', function (e) {
	if (current_file_layer)
	{
//		current_file_layer.remove();
		control_elevation.clear();
		control_elevation.show(false);
	}
});

control_filelayer.loader.on('data:loaded', function (e){
	layers_control.addOverlay(e.layer, e.filename);

	current_file_layer = e.layer;
	if (control_elevation._maxElevation != 0)
		control_elevation.show(true);

    e.layer.bindPopup((layer) => {
    	let html = `<b>${e.filename}</b><br>`;
    	if (layer._latlngs)
    	{
			html += `<br><b>Points</b>: ${layer._latlngs.length}`;
			html += `<br><b>Length</b>: ${round_prec(get_path_length(layer) / 1000, 2)} km`;
    	}
    	return html;
    });
});

map.on('moveend', function(evt) {
	map_changed();
});

let has_base = false;

function add_layer(name, url, params)
{
	const layer = L.tileLayer(
		url,
		params
	);
	if (params.base)
	{
		layers_control.addBaseLayer(
			layer,
			params.title
		);

		if (!has_base)
		{
			layer.addTo(map);
			has_base = true;
			map.setView([params.lat, params.lng], params.zoom);
		}
	}
	else
	{
		layers_control.addOverlay(
			layer,
			params.title
		);
		layer.addTo(map);
	}
}
