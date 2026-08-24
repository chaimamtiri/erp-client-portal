import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule, DOCUMENT } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { MatButtonModule } from '@angular/material/button';
import { MatTableModule } from '@angular/material/table';
import { MatChipsModule } from '@angular/material/chips';
import { BreadcrumbComponent } from '../../ui/breadcrumb/breadcrumb.component';
import { InvoicesService } from '../../core/services/invoices.service';
import { ProfileService } from '../../core/services/profile.service';
import { Facture } from '../../core/services/api-config.service';
import { TranslatePipe } from '@ngx-translate/core';

@Component({
  selector: 'app-invoices',
  imports: [CommonModule, MatCardModule, MatIconModule, MatButtonModule, MatTableModule, MatChipsModule, BreadcrumbComponent, TranslatePipe],
  templateUrl: './invoices.component.html',
  styleUrl: './invoices.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class InvoicesComponent implements OnInit {
  protected readonly invoicesService: InvoicesService = inject(InvoicesService);
  private readonly profileService = inject(ProfileService);
  private readonly document: Document = inject(DOCUMENT);

  protected readonly displayedColumns = ['numero', 'customer', 'total_ttc', 'date_facture', 'est_solder', 'actions'];
  protected readonly dataSource = this.invoicesService.invoices;

  protected readonly downloadingId = signal<number | null>(null);
  protected readonly sendingId = signal<number | null>(null);

  ngOnInit(): void {
    const clientId = this.profileService.profile()?.client_id ?? undefined;
    this.invoicesService.loadInvoices(clientId);
  }

  protected downloadInvoice(invoice: Facture): void {
    this.downloadingId.set(invoice.id);
    this.invoicesService.downloadPdf(invoice.id).subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        const link = this.document.createElement('a');
        link.href = url;
        link.download = `facture-${invoice.numero}.pdf`;
        link.click();
        URL.revokeObjectURL(url);
        this.downloadingId.set(null);
      },
      error: (err) => {
        console.error('Failed to download invoice PDF', err);
        this.downloadingId.set(null);
      }
    });
  }

  protected sendInvoiceEmail(invoice: Facture): void {
    this.sendingId.set(invoice.id);
    this.invoicesService.sendByEmail(invoice.id).subscribe({
      next: () => {
        this.sendingId.set(null);
      },
      error: (err) => {
        console.error('Failed to send invoice email', err);
        this.sendingId.set(null);
      }
    });
  }
}
