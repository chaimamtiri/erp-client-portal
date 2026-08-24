import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MatTableModule } from '@angular/material/table';
import { MatIconModule } from '@angular/material/icon';
import { TranslatePipe, TranslateService } from '@ngx-translate/core';
import { Observable, finalize, switchMap, of } from 'rxjs';
import { AdminArticlesService } from '../../core/services/admin-articles.service';
import { Article } from '../../core/services/api-config.service';

@Component({
  selector: 'app-admin-products',
  imports: [
    ReactiveFormsModule,
    MatCardModule,
    MatFormFieldModule,
    MatInputModule,
    MatButtonModule,
    MatCheckboxModule,
    MatTableModule,
    MatIconModule,
    TranslatePipe
  ],
  templateUrl: './admin-products.component.html',
  styleUrl: './admin-products.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class AdminProductsComponent implements OnInit {
  private readonly fb = inject(FormBuilder);
  private readonly articlesService = inject(AdminArticlesService);
  private readonly translate = inject(TranslateService);

  readonly displayedColumns = ['nom', 'reference', 'prix_vente_ttc', 'stock_disponible', 'est_bloque', 'actions'];
  readonly articles = this.articlesService.articles;
  readonly isLoading = this.articlesService.isLoading;

  readonly isSubmitting = signal(false);
  readonly feedbackMessage = signal<string | null>(null);
  readonly feedbackType = signal<'success' | 'error'>('success');
  readonly editingId = signal<number | null>(null);

  readonly selectedFile = signal<File | null>(null);
  readonly imagePreview = signal<string | null>(null);
  readonly isUploading = signal(false);

  readonly productForm: FormGroup = this.fb.group({
    nom: ['', [Validators.required]],
    reference: [''],
    description: [''],
    prix_vente_ht: [0, [Validators.required, Validators.min(0)]],
    prix_vente_ttc: [0, [Validators.required, Validators.min(0)]],
    stock_disponible: [0, [Validators.min(0)]],
    image: [''],
    est_service: [false]
  });

  ngOnInit(): void {
    this.articlesService.loadArticles();
  }

  edit(article: Article): void {
    this.editingId.set(article.id);
    this.selectedFile.set(null);
    this.imagePreview.set(article.image ?? null);
    this.productForm.patchValue({
      nom: article.nom,
      reference: article.reference ?? '',
      description: article.description ?? '',
      prix_vente_ht: article.prix_vente_ht ?? 0,
      prix_vente_ttc: article.prix_vente_ttc ?? 0,
      stock_disponible: article.stock_disponible ?? 0,
      image: article.image ?? '',
      est_service: article.est_service
    });
  }

  cancelEdit(): void {
    this.editingId.set(null);
    this.selectedFile.set(null);
    this.imagePreview.set(null);
    this.productForm.reset({
      nom: '', reference: '', description: '',
      prix_vente_ht: 0, prix_vente_ttc: 0, stock_disponible: 0,
      image: '', est_service: false
    });
  }

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;

    if (!file.type.startsWith('image/')) {
      this.feedbackType.set('error');
      this.feedbackMessage.set('Please select an image file.');
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      this.feedbackType.set('error');
      this.feedbackMessage.set('Image must be smaller than 5MB.');
      return;
    }

    this.selectedFile.set(file);

    const reader = new FileReader();
    reader.onload = () => this.imagePreview.set(reader.result as string);
    reader.readAsDataURL(file);
  }

  removeImage(): void {
    this.selectedFile.set(null);
    this.imagePreview.set(null);
    this.productForm.patchValue({ image: '' });
  }

  submit(): void {
    if (this.productForm.invalid) {
      this.productForm.markAllAsTouched();
      return;
    }

    this.isSubmitting.set(true);
    this.feedbackMessage.set(null);

    const file = this.selectedFile();

    let upload$: Observable<{ url: string } | null>;
    if (file) {
      this.isUploading.set(true);
      upload$ = this.articlesService.uploadImage(file);
    } else {
      upload$ = of(null);
    }

    upload$.pipe(
      switchMap((result) => {
        this.isUploading.set(false);
        const payload = {
          ...this.productForm.value,
          image: result?.url ?? this.productForm.value.image
        };
        const id = this.editingId();
        return id
          ? this.articlesService.updateArticle(id, payload)
          : this.articlesService.createArticle(payload);
      }),
      finalize(() => this.isSubmitting.set(false))
    ).subscribe({
      next: () => {
        this.feedbackType.set('success');
        this.feedbackMessage.set(this.translate.instant(this.editingId() ? 'ADMIN.PRODUCTS.UPDATED' : 'ADMIN.PRODUCTS.CREATED'));
        this.cancelEdit();
        this.articlesService.loadArticles();
      },
      error: (error: any) => {
        this.feedbackType.set('error');
        this.feedbackMessage.set(error?.error?.error ?? this.translate.instant('ADMIN.PRODUCTS.ERROR'));
      }
    });
  }

  toggleBlock(article: Article): void {
    this.articlesService.updateArticle(article.id, { est_bloque: !article.est_bloque }).subscribe({
      next: () => this.articlesService.loadArticles()
    });
  }

  remove(article: Article): void {
    if (!confirm(this.translate.instant('ADMIN.PRODUCTS.CONFIRM_DELETE'))) return;
    this.articlesService.deleteArticle(article.id).subscribe({
      next: () => this.articlesService.loadArticles()
    });
  }
}
