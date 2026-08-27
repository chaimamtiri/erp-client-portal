import {
  ChangeDetectionStrategy,
  Component,
  computed,
  inject,
  signal
} from '@angular/core';

import { CommonModule } from '@angular/common';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { Router } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';

import { BreadcrumbComponent } from '../../ui/breadcrumb/breadcrumb.component';

import { CartService } from '../../core/services/cart.service';

import {
  OrdersService,
  PlaceOrderItem,
  PlaceOrderResponse
} from '../../core/services/orders.service';

import { ProductsService } from '../../core/services/products.service';

import { ProfileService } from '../../core/services/profile.service';
import { AddressesService } from '../../core/services/addresses.service';

import {
  DeliveryLocationComponent,
  DeliveryLocation
} from '../delivery-location/delivery-location.component';

import { TranslatePipe } from '@ngx-translate/core';


@Component({
  selector: 'app-cart',

  standalone: true,

  imports: [
    CommonModule,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    BreadcrumbComponent,
    DeliveryLocationComponent,
    TranslatePipe
  ],

  templateUrl: './cart.component.html',

  styleUrl: './cart.component.css',

  changeDetection: ChangeDetectionStrategy.OnPush
})
export class CartComponent {

  private readonly cartService =
    inject(CartService);

  private readonly ordersService =
    inject(OrdersService);

  private readonly addressesService =
    inject(AddressesService);

  private readonly profileService =
    inject(ProfileService);

  private readonly productsService =
    inject(ProductsService);

  private readonly router =
    inject(Router);


  protected cartItems =
    this.cartService.cartItems$;


  protected subtotal = computed(() =>
    this.cartService.getSubtotal()
  );


  protected shippingCost = computed(() =>
    this.cartService.getShippingCost()
  );


  protected total = computed(() =>
    this.cartService.getTotal()
  );


  protected isPlacingOrder =
    signal(false);


  protected orderError =
    signal<string | null>(null);


  // ---- Shipping location (chosen fresh on the map, every checkout) ----

  protected selectedLocation =
    signal<DeliveryLocation | null>(null);


  onLocationSelected(
    location: DeliveryLocation
  ): void {

    this.selectedLocation.set(location);
  }


  updateQuantity(
    productId: number,
    quantity: number
  ): void {

    this.cartService.updateQuantity(
      productId,
      quantity
    );
  }


  removeFromCart(
    productId: number
  ): void {

    this.cartService.removeFromCart(
      productId
    );
  }


  placeOrder(): void {

    const items =
      this.cartItems();


    if (items.length === 0) {
      return;
    }


    const location =
      this.selectedLocation();


    if (!location) {

      this.orderError.set(
        'Please choose a shipping location on the map before placing your order.'
      );

      return;
    }


    const clientId =
      this.profileService.profile()?.clientId ??
      this.profileService.profile()?.client_id;


    if (!clientId) {

      this.orderError.set(
        'Unable to determine your account. Please refresh and try again.'
      );

      return;
    }


    this.isPlacingOrder.set(true);

    this.orderError.set(null);


    // Step 1: persist the picked coordinates as an address record,
    // since the backend order endpoint requires an adresse_id.
    this.addressesService
      .create({
        client_id: clientId,
        societe: '',
        adresse: 'Shipping location',
        complement: '',
        latitude: location.latitude,
        longitude: location.longitude,
        est_default: false,
        est_livraison: true
      })
      .subscribe({

        next: (createdAddress) => {

          if (!createdAddress.id) {

            this.isPlacingOrder.set(false);

            this.orderError.set(
              'Failed to save shipping location. Please try again.'
            );

            return;
          }


          this.submitOrder(
            items,
            createdAddress.id
          );
        },

        error: () => {

          this.isPlacingOrder.set(false);

          this.orderError.set(
            'Failed to save shipping location. Please try again.'
          );
        }
      });
  }


  private submitOrder(
    items: ReturnType<typeof this.cartItems>,
    adresseId: number
  ): void {

    const payload: PlaceOrderItem[] =
      items.map(item => ({
        article_id: item.id,
        quantite: item.quantity
      }));


    this.ordersService
      .placeOrder(payload, adresseId)
      .subscribe({

        next: (
          order: PlaceOrderResponse
        ) => {

          /*
           * The backend has successfully:
           *
           * 1. Created the order with the chosen shipping location.
           * 2. Decreased Article.stock_disponible.
           * 3. Committed the transaction.
           *
           * Now reload the shop.
           */
          this.productsService.refresh();


          this.isPlacingOrder.set(false);


          this.cartService.clearCart();

          this.selectedLocation.set(null);


          this.router.navigate(
            ['/orders/detail'],
            {
              queryParams: {
                orderId: order.id
              }
            }
          );
        },


        error: (
          err: HttpErrorResponse
        ) => {

          this.isPlacingOrder.set(false);


          if (
            err.status === 409 &&
            err.error?.items
          ) {

            const names =
              err.error.items
                .map(
                  (item: { nom: string }) =>
                    item.nom
                )
                .join(', ');


            this.orderError.set(
              `Not enough stock for: ${names}`
            );

          } else {

            this.orderError.set(
              err.error?.error ??
              'Failed to place order. Please try again.'
            );
          }
        }
      });
  }
}
