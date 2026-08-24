import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { ActivatedRoute } from '@angular/router';
import { BreadcrumbComponent } from '../../ui/breadcrumb/breadcrumb.component';
import { OrdersService, OrderDetail } from '../../core/services/orders.service';
import { TranslatePipe } from '@ngx-translate/core';
import { TranslateService } from '@ngx-translate/core';

@Component({
  selector: 'app-order-detail',
  imports: [MatCardModule, MatIconModule, BreadcrumbComponent, TranslatePipe],
  templateUrl: './order-detail.component.html',
  styleUrl: './order-detail.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class OrderDetailComponent implements OnInit {
  private readonly route: ActivatedRoute = inject(ActivatedRoute);
  private readonly ordersService: OrdersService = inject(OrdersService);
  private readonly translate: TranslateService = inject(TranslateService);

  protected order = signal<OrderDetail | null>(null);
  protected loading = signal(false);
  protected loadError = signal(false);

  ngOnInit(): void {
    const orderId = this.route.snapshot.queryParamMap.get('orderId');
    if (!orderId) {
      this.loadError.set(true);
      return;
    }

    this.loading.set(true);
    this.ordersService.getOrderById(Number(orderId)).subscribe({
      next: (detail) => {
        this.order.set(detail);
        this.loading.set(false);
      },
      error: () => {
        this.loadError.set(true);
        this.loading.set(false);
      }
    });
  }

  formatDate(date: string | Date): string {
    const locale = this.translate.currentLang() === 'ar' ? 'ar' : this.translate.currentLang() === 'en' ? 'en-US' : 'fr-FR';
    return new Date(date).toLocaleDateString(locale, {
      day: 'numeric',
      month: 'long',
      year: 'numeric'
    });
  }
}
