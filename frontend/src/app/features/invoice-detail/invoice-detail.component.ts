import { ChangeDetectionStrategy, Component, inject, OnInit, signal } from '@angular/core';
import { CommonModule, DOCUMENT } from '@angular/common';
import { ActivatedRoute } from '@angular/router';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { MatButtonModule } from '@angular/material/button';
import { BreadcrumbComponent } from '../../ui/breadcrumb/breadcrumb.component';
import { InvoicesService } from '../../core/services/invoices.service';
import { TranslatePipe, TranslateService } from '@ngx-translate/core';

@Component({
  selector: 'app-invoice-detail',
  imports: [CommonModule, MatCardModule, MatIconModule, MatButtonModule, BreadcrumbComponent, TranslatePipe],
  templateUrl: './invoice-detail.component.html',
  styleUrl: './invoice-detail.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class InvoiceDetailComponent implements OnInit {
  protected readonly invoicesService: InvoicesService = inject(InvoicesService);
  private readonly route: ActivatedRoute = inject(ActivatedRoute);
  private readonly translate: TranslateService = inject(TranslateService);
  private readonly document: Document = inject(DOCUMENT);

  invoice: any;
  loading = true;
  notFound = false;

  protected readonly downloading = signal(false);
  protected readonly sending = signal(false);

  ngOnInit(): void {
    const invoiceId = this.route.snapshot.queryParamMap.get('invoiceId');
    if (!invoiceId) {
      this.loading = false;
      this.notFound = true;
      return;
    }

    this.invoice = this.invoicesService.getInvoiceById(Number(invoiceId));
    if (this.invoice) this.loading = false;

    this.invoicesService.fetchInvoiceById(Number(invoiceId)).subscribe({
      next: (inv) => {
        this.invoice = inv;
        this.loading = false;
      },
      error: () => {
        this.loading = false;
        if (!this.invoice) this.notFound = true;
      }
    });
  }

  formatDate(date: Date): string {
    const locale = this.translate.currentLang() === 'ar' ? 'ar' : this.translate.currentLang() === 'en' ? 'en-US' : 'fr-FR';
    return new Date(date).toLocaleDateString(locale);
  }

  downloadInvoice(): void {
    if (!this.invoice) return;
    this.downloading.set(true);
    this.invoicesService.downloadPdf(this.invoice.id).subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        const link = this.document.createElement('a');
        link.href = url;
        link.download = `facture-${this.invoice.numero}.pdf`;
        link.click();
        URL.revokeObjectURL(url);
        this.downloading.set(false);
      },
      error: (err) => {
        console.error('Failed to download invoice PDF', err);
        this.downloading.set(false);
      }
    });
  }

  sendInvoiceEmail(): void {
    if (!this.invoice) return;
    this.sending.set(true);
    this.invoicesService.sendByEmail(this.invoice.id).subscribe({
      next: () => {
        this.sending.set(false);
      },
      error: (err) => {
        console.error('Failed to send invoice email', err);
        this.sending.set(false);
      }
    });
  }
}
