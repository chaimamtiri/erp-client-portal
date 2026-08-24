import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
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
    TranslatePipe
  ],
  templateUrl: './cart.component.html',
  styleUrl: './cart.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class CartComponent {
  private readonly cartService = inject(CartService);
  private readonly ordersService = inject(OrdersService);
  private readonly router = inject(Router);

  protected cartItems = this.cartService.cartItems$;

  protected subtotal = computed(() => this.cartService.getSubtotal());
  protected shippingCost = computed(() => this.cartService.getShippingCost());
  protected total = computed(() => this.cartService.getTotal());

  protected isPlacingOrder = signal(false);
  protected orderError = signal<string | null>(null);

  updateQuantity(productId: number, quantity: number): void {
    this.cartService.updateQuantity(productId, quantity);
  }

  removeFromCart(productId: number): void {
    this.cartService.removeFromCart(productId);
  }

  placeOrder(): void {
    const items = this.cartItems();

    if (items.length === 0) {
      return;
    }

    this.isPlacingOrder.set(true);
    this.orderError.set(null);

    const payload: PlaceOrderItem[] = items.map(item => ({
      article_id: item.id,
      quantite: item.quantity
    }));

    this.ordersService.placeOrder(payload).subscribe({
      next: (order: PlaceOrderResponse) => {
        this.isPlacingOrder.set(false);
        this.cartService.clearCart();

        this.router.navigate(['/orders/detail'], {
          queryParams: {
            orderId: order.id
          }
        });
      },

      error: (err: HttpErrorResponse) => {
        this.isPlacingOrder.set(false);

        if (err.status === 409 && err.error?.items) {
          const names = err.error.items
            .map((item: { nom: string }) => item.nom)
            .join(', ');

          this.orderError.set(`Not enough stock for: ${names}`);
        } else {
          this.orderError.set(
            err.error?.error ?? 'Failed to place order. Please try again.'
          );
        }
      }
    });
  }
}
