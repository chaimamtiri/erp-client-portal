import {
  AfterViewInit,
  ChangeDetectionStrategy,
  Component,
  EventEmitter,
  Input,
  OnDestroy,
  Output
} from '@angular/core';
import * as L from 'leaflet';

// Leaflet's default marker icon paths don't resolve correctly through
// Angular's build pipeline — this points them at the actual package assets.
delete (L.Icon.Default.prototype as any)._getIconUrl;

L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'leaflet/dist/images/marker-icon-2x.png',
  iconUrl: 'leaflet/dist/images/marker-icon.png',
  shadowUrl: 'leaflet/dist/images/marker-shadow.png'
});

export interface DeliveryLocation {
  latitude: number;
  longitude: number;
}

@Component({
  selector: 'app-delivery-location',
  standalone: true,
  templateUrl: './delivery-location.component.html',
  styleUrl: './delivery-location.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class DeliveryLocationComponent
  implements AfterViewInit, OnDestroy {

  @Input()
  initialLocation: DeliveryLocation | null = null;

  @Output()
  locationSelected =
    new EventEmitter<DeliveryLocation>();

  private map?: L.Map;
  private marker?: L.Marker;

  protected latitude: number | null = null;
  protected longitude: number | null = null;

  ngAfterViewInit(): void {
    setTimeout(() => {
      this.initializeMap();
    });
  }

  private initializeMap(): void {
    const defaultLatitude =
      this.initialLocation?.latitude ?? 36.8065;

    const defaultLongitude =
      this.initialLocation?.longitude ?? 10.1815;

    this.map = L.map('delivery-map', {
      center: [
        defaultLatitude,
        defaultLongitude
      ],
      zoom: 13
    });

    L.tileLayer(
      'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
      {
        maxZoom: 19,
        attribution:
          '&copy; OpenStreetMap contributors'
      }
    ).addTo(this.map);

    this.marker = L.marker(
      [
        defaultLatitude,
        defaultLongitude
      ],
      {
        draggable: true
      }
    ).addTo(this.map);

    this.setLocation(
      defaultLatitude,
      defaultLongitude
    );

    this.marker.on(
      'dragend',
      () => {
        this.updateMarkerLocation();
      }
    );

    this.map.on(
      'click',
      (event: L.LeafletMouseEvent) => {
        this.setMarkerPosition(
          event.latlng.lat,
          event.latlng.lng
        );
      }
    );
  }

  private updateMarkerLocation(): void {
    if (!this.marker) {
      return;
    }
    const position =
      this.marker.getLatLng();
    this.setLocation(
      position.lat,
      position.lng
    );
  }

  private setMarkerPosition(
    latitude: number,
    longitude: number
  ): void {
    if (!this.marker) {
      return;
    }
    this.marker.setLatLng([
      latitude,
      longitude
    ]);
    this.setLocation(
      latitude,
      longitude
    );
  }

  private setLocation(
    latitude: number,
    longitude: number
  ): void {
    this.latitude = latitude;
    this.longitude = longitude;
    this.locationSelected.emit({
      latitude,
      longitude
    });
  }

  ngOnDestroy(): void {
    this.map?.remove();
  }
}
