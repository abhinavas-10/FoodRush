import 'leaflet/dist/leaflet.css'
import { CircleMarker, MapContainer, Polyline, TileLayer, Tooltip } from 'react-leaflet'
import type { LatLngExpression } from 'leaflet'

type Point={latitude:string;longitude:string;simulated?:boolean}|null|undefined
export default function DeliveryMap({restaurant,destination,partner}:{restaurant:Point;destination:Point;partner:Point}){
  const origin=restaurant?[Number(restaurant.latitude),Number(restaurant.longitude)] as LatLngExpression:null
  const drop=destination?[Number(destination.latitude),Number(destination.longitude)] as LatLngExpression:null
  const rider=partner?[Number(partner.latitude),Number(partner.longitude)] as LatLngExpression:null
  const center=(rider||origin||drop||[12.9716,77.5946]) as LatLngExpression
  if(!origin&&!drop)return <div className="tracking-map-empty"><strong>Map location not set</strong><span>Add a restaurant location and a delivery pin to see the route.</span></div>
  return <div className="tracking-map" role="region" aria-label="Food delivery map"><MapContainer center={center} zoom={13} scrollWheelZoom><TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"/><>{origin&&<CircleMarker center={origin} radius={9} pathOptions={{color:'#176b4d',fillColor:'#1c9769',fillOpacity:.95}}><Tooltip permanent>Restaurant</Tooltip></CircleMarker>}{drop&&<CircleMarker center={drop} radius={9} pathOptions={{color:'#cc5d32',fillColor:'#e98050',fillOpacity:.95}}><Tooltip permanent>Delivery address</Tooltip></CircleMarker>}{rider&&<CircleMarker center={rider} radius={8} pathOptions={{color:'#294b99',fillColor:'#4774cd',fillOpacity:.95}}><Tooltip permanent>{partner?.simulated?'Rider · simulated':'Delivery partner'}</Tooltip></CircleMarker>}{origin&&drop&&<Polyline positions={rider?[origin,rider,drop]:[origin,drop]} pathOptions={{color:'#4774cd',weight:4,dashArray:'7 9'}}/>}</></MapContainer>{partner?.simulated&&<span className="map-simulation-label">Simulated delivery location</span>}</div>
}
