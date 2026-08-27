import { Injectable, inject, signal, computed } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';

export interface AdminOrder {
  id: number;
  numero: string;
  date_commande: string | null;
  total_ht: number;
  total_ttc: number;
  est_valider: boolean;
  est_solder: boolean;
  solde_du: number;
}

export interface ConfirmOrderResponse {
  id: number;
  numero: string;
  est_valider: boolean;
  bon_livraison_id: number;
  bon_livraison_numero: string;
}

@Injectable({
  providedIn: 'root'
})
export class AdminOrdersService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = `${environment.apiUrl}/orders`;

  private readonly ordersData = signal<AdminOrder[]>([]);
  private readonly loadingState = signal(false);

  readonly orders = computed(() => this.ordersData());
  readonly isLoading = computed(() => this.loadingState());

  // Admins can call this with no client_id to see orders across every
  // client. Only orders awaiting confirmation are relevant here.
  loadPendingOrders(): void {
    this.loadingState.set(true);

    this.http
      .get<{ items: AdminOrder[] }>(
        `${this.baseUrl}?est_valider=false&per_page=100`
      )
      .subscribe({
        next: (response) => {
          this.ordersData.set(response.items);
          this.loadingState.set(false);
        },
        error: () => {
          this.ordersData.set([]);
          this.loadingState.set(false);
        }
      });
  }

  confirmOrder(id: number): Observable<ConfirmOrderResponse> {
    return this.http.post<ConfirmOrderResponse>(
      `${this.baseUrl}/${id}/confirm`,
      {}
    );
  }
}
