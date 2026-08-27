import { Injectable, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, tap } from 'rxjs';

import { ApiConfigService } from './api-config.service';
import { AddressesService } from './addresses.service';


export interface Address {
  id?: number;

  client_id?: number | null;

  societe: string;
  adresse: string;
  complement: string;

  ville_id?: number | null;

  latitude?: number | null;
  longitude?: number | null;

  email?: string | null;

  est_default?: boolean;
  est_livraison?: boolean;
  est_supprime?: boolean;

  // Backend/frontend friendly aliases
  title?: string | null;
  line?: string | null;
  city?: string | null;
  default?: boolean;
}


export interface UserProfile {
  id: number;
  email: string;
  nom: string;
  name: string;

  roles: string[];
  role: string;

  clientId: number | null;
  client_id?: number | null;

  phone?: string;
  company?: string;

  addresses?: Address[];
}


@Injectable({
  providedIn: 'root'
})
export class ProfileService {

  private readonly http =
    inject(HttpClient);

  private readonly apiConfig =
    inject(ApiConfigService);

  private readonly addressesService =
    inject(AddressesService);


  private readonly _profile =
    signal<UserProfile | null>(null);

  private readonly _addresses =
    signal<Address[]>([]);


  readonly profile =
    this._profile.asReadonly();

  readonly addresses =
    this._addresses.asReadonly();


  constructor() {
    this.loadProfileFromStorage();
  }


  // ==========================================================
  // CURRENT USER
  // ==========================================================

  loadCurrentUser(): Observable<UserProfile> {

    return this.http
      .get<UserProfile>(
        this.apiConfig.getApiUrl('/auth/me')
      )
      .pipe(

        tap((user: UserProfile) => {

          this.setProfile(user);

          const clientId =
            user.clientId ??
            user.client_id;

          if (clientId) {
            this.loadAddresses(clientId);
          }

        })

      );
  }


  // ==========================================================
  // LOAD ADDRESSES
  // ==========================================================

  loadAddresses(clientId: number): void {

    this.addressesService
      .getByClient(clientId)
      .subscribe({

        next: (addresses) => {

          this._addresses.set(
            addresses
          );

        },

        error: () => {

          this._addresses.set([]);

        }

      });
  }


  // ==========================================================
  // PROFILE
  // ==========================================================

  setProfile(
    user: Partial<UserProfile>
  ): void {

    const mapped: UserProfile = {

      id:
        user.id ??
        0,

      email:
        user.email ??
        '',

      nom:
        user.nom ??
        user.name ??
        '',

      name:
        user.name ??
        user.nom ??
        '',

      roles:
        user.roles ??
        [],

      role:
        user.roles?.[0] ??
        user.role ??
        '',

      clientId:
        user.clientId ??
        user.client_id ??
        null,

      client_id:
        user.client_id ??
        user.clientId ??
        null,

      phone:
        user.phone ??
        '',

      company:
        user.company ??
        '',

      addresses:
        user.addresses ??
        []

    };


    this._profile.set(mapped);

    localStorage.setItem(
      'userProfile',
      JSON.stringify(mapped)
    );
  }


  loadProfileFromStorage(): void {

    const stored =
      localStorage.getItem(
        'userProfile'
      );

    if (!stored) {
      return;
    }

    try {

      const parsed =
        JSON.parse(stored);

      this.setProfile(parsed);

    } catch {

      this._profile.set(null);

    }
  }


  updateProfile(
    data: Partial<UserProfile>
  ): Observable<UserProfile> {

    return this.http
      .put<UserProfile>(
        this.apiConfig.getApiUrl(
          '/auth/profile'
        ),
        data
      )
      .pipe(

        tap((updated) =>
          this.setProfile(updated)
        )

      );
  }


  // ==========================================================
  // CREATE ADDRESS
  // ==========================================================

  addAddress(
    address: Address
  ): void {

    const clientId =
      this.profile()?.clientId ??
      this.profile()?.client_id;

    if (!clientId) {
      return;
    }


    const payload: Address = {

      ...address,

      client_id:
        clientId,

      est_livraison:
        address.est_livraison ??
        true

    };


    this.addressesService
      .create(payload)
      .subscribe({

        next: (created) => {

          this._addresses.update(
            list => [
              ...list,
              created
            ]
          );

        },

        error: (error) => {

          console.error(
            'Failed to create address',
            error
          );

        }

      });
  }


  // ==========================================================
  // UPDATE ADDRESS
  // ==========================================================

  updateAddress(
    index: number,
    address: Address
  ): void {

    const current =
      this._addresses()[index];

    if (!current?.id) {
      return;
    }


    this.addressesService
      .update(
        current.id,
        address
      )
      .subscribe({

        next: (updated) => {

          this._addresses.update(
            list => {

              const copy = [
                ...list
              ];

              copy[index] =
                updated;

              return copy;

            }
          );

        },

        error: (error) => {

          console.error(
            'Failed to update address',
            error
          );

        }

      });
  }


  // ==========================================================
  // DELETE ADDRESS
  // ==========================================================

  deleteAddress(
    index: number
  ): void {

    const current =
      this._addresses()[index];

    if (!current?.id) {
      return;
    }


    this.addressesService
      .delete(current.id)
      .subscribe({

        next: () => {

          this._addresses.update(
            list =>
              list.filter(
                (_, i) =>
                  i !== index
              )
          );

        },

        error: (error) => {

          console.error(
            'Failed to delete address',
            error
          );

        }

      });
  }


  // ==========================================================
  // DEFAULT ADDRESS
  // ==========================================================

  setDefaultAddress(
    index: number
  ): void {

    const addresses =
      this._addresses();

    const selected =
      addresses[index];

    if (!selected?.id) {
      return;
    }


    /*
     * We persist the default flag
     * through the backend.
     *
     * We also mark the address as
     * a delivery address.
     */

    this.addressesService
      .update(

        selected.id,

        {
          est_default: true,
          est_livraison: true
        }

      )
      .subscribe({

        next: () => {

          /*
           * Update the local state.
           */

          this._addresses.update(
            list =>
              list.map(
                (address, i) => ({
                  ...address,

                  est_default:
                    i === index
                })
              )
          );

        },

        error: (error) => {

          console.error(
            'Failed to set default address',
            error
          );

        }

      });
  }


  // ==========================================================
  // RESET
  // ==========================================================

  resetProfile(): void {

    this._profile.set(null);

    this._addresses.set([]);

    localStorage.removeItem(
      'userProfile'
    );
  }


  // ==========================================================
  // ADMIN
  // ==========================================================

  isAdmin(): boolean {

    return (
      this._profile()
        ?.roles
        ?.includes('ROLE_ADMIN')
      ?? false
    );
  }

}
