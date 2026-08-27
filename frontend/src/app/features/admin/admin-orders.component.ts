import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  inject,
  signal
} from '@angular/core';

import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatTableModule } from '@angular/material/table';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';

import { TranslatePipe, TranslateService } from '@ngx-translate/core';

import {
  AdminOrdersService,
  AdminOrder,
  ConfirmOrderResponse
} from '../../core/services/admin-orders.service';

@Component({
  selector: 'app-admin-orders',

  imports: [
    CommonModule,
    MatCardModule,
    MatTableModule,
    MatButtonModule,
    MatIconModule,
    TranslatePipe
  ],

  templateUrl: './admin-orders.component.html',
  styleUrl: './admin-orders.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class AdminOrdersComponent implements OnInit {

  private readonly ordersService =
    inject(AdminOrdersService);

  private readonly translate =
    inject(TranslateService);

  readonly displayedColumns = [
    'numero',
    'date_commande',
    'total_ttc',
    'est_valider',
    'actions'
  ];

  readonly orders = this.ordersService.orders;
  readonly isLoading = this.ordersService.isLoading;

  readonly confirmingId = signal<number | null>(null);
  readonly feedbackMessage = signal<string | null>(null);
  readonly feedbackType = signal<'success' | 'error'>('success');

  ngOnInit(): void {
    this.ordersService.loadPendingOrders();
  }

  confirm(order: AdminOrder): void {

    this.confirmingId.set(order.id);
    this.feedbackMessage.set(null);

    this.ordersService
      .confirmOrder(order.id)
      .subscribe({

        next: (result: ConfirmOrderResponse) => {

          this.confirmingId.set(null);

          this.feedbackType.set('success');

          this.feedbackMessage.set(
            `Order ${result.numero} confirmed — delivery ${result.bon_livraison_numero} created.`
          );

          this.ordersService.loadPendingOrders();
        },

        error: (error: any) => {

          this.confirmingId.set(null);

          this.feedbackType.set('error');

          this.feedbackMessage.set(
            error?.error?.error ?? 'Failed to confirm order.'
          );
        }
      });
  }
}
