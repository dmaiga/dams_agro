from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from finance.forms import (
    FORMULAIRES_PAR_TYPE, USAGES_DEPENSE, CategorieForm, ProductionAgentForm, ProduitForm, StockForm,
)
from finance.models import Categorie, Operation, ProductionAgent, Produit
from finance.services import annuler_operation, modifier_operation, totaux


def _ecrans(operation):
    """(détail, correction) de l'interface téléphone pour une opération saisie au champ : une vente
    (views_ventes.py) ou une dépense (views_depenses.py). None pour une opération d'engagement."""
    if operation.est_generee:
        return None
    if operation.operation_type == 'revenu':
        return 'vente_detail', 'vente_update'
    return 'depense_detail', 'depense_update'


def finance_requise(vue):
    """Pages de la finance : responsable financier connecté ; un superviseur est refusé (403), même par l'URL."""

    @login_required
    @wraps(vue)
    def enveloppe(request, *args, **kwargs):
        if request.user.est_superviseur:
            raise PermissionDenied
        return vue(request, *args, **kwargs)

    return enveloppe


@finance_requise
def category_list(request):
    """Catégories des dépenses (menu « Plus ») : celles proposées à la saisie d'une dépense, et l'ajout d'une
    nouvelle. Les autres (revenus, stock) restent listées à part, jusqu'au tri de l'étape 4."""
    form = CategorieForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        categorie = form.save()
        messages.success(request, f"Catégorie « {categorie.nom} » ajoutée.")
        return redirect('category_list')
    categories = Categorie.objects.annotate(nb_operations=Count('operations')).order_by('nom')
    return render(request, 'finance/categories/list.html', {
        'form': form,
        'proposees': [c for c in categories if c.usage_type in USAGES_DEPENSE],
        'autres': [c for c in categories if c.usage_type not in USAGES_DEPENSE],
    })


@finance_requise
def operation_list(request):

    # Les opérations générées automatiquement par un engagement financier
    # (avance de trésorerie / remboursement) sont gérées depuis l'app
    # engagements, pas ici, pour ne pas mélanger les deux vues.
    operations = Operation.objects.filter(
        engagement_origine__isnull=True,
        remboursement_origine__isnull=True,
    ).select_related('categorie')

    context = {
        'operations': operations,
        **totaux(operations),
    }

    return render(
        request,
        'finance/operations/list.html',
        context
    )


@finance_requise
def operation_detail(request, pk):

    operation = get_object_or_404(
        Operation.objects.select_related('categorie'),
        pk=pk
    )

    if _ecrans(operation):
        return redirect(_ecrans(operation)[0], pk=operation.pk)

    context = {
        'operation': operation,
        'historique': operation.historique.select_related('utilisateur'),
    }

    return render(
        request,
        'finance/operations/detail.html',
        context
    )


@finance_requise
def operation_entry(request):

    return render(
        request,
        'finance/operations/entry_forms.html'
    )


def _saisir(request, form_class, gabarit):

    if request.method == 'POST':

        form = form_class(request.POST)

        if form.is_valid():

            form.save()

            return redirect(
                'operation_list'
            )

    else:

        form = form_class()

    return render(
        request,
        gabarit,
        {
            'form': form
        }
    )


@finance_requise
def revenue_create(request):
    """Ancienne saisie d'une vente : la vente se saisit désormais sur l'écran des ventes."""
    return redirect('vente_create')


@finance_requise
def expense_create(request):
    """Ancienne saisie d'une dépense : elle se saisit désormais sur l'écran des dépenses."""
    return redirect('depense_create')


@finance_requise
def stock_create(request):
    return _saisir(request, StockForm, 'finance/operations/stock_form.html')


@finance_requise
def operation_update(request, pk):
    """Corriger une opération : on la modifie, l'historique garde l'avant et l'après."""

    operation = get_object_or_404(Operation, pk=pk)

    if _ecrans(operation):
        return redirect(_ecrans(operation)[1], pk=operation.pk)

    if operation.est_generee or operation.est_annulee:
        messages.error(
            request,
            "Cette opération ne se modifie pas ici (annulée, ou issue d'un engagement)."
        )
        return redirect('operation_detail', pk=operation.pk)

    form_class = FORMULAIRES_PAR_TYPE[operation.operation_type]

    if request.method == 'POST':

        form = form_class(request.POST, instance=operation)

        if form.is_valid():

            try:
                change = modifier_operation(
                    operation=operation, form=form, utilisateur=request.user,
                    motif=form.cleaned_data.get('motif', ''),
                )
            except ValidationError as erreur:
                messages.error(request, ' '.join(erreur.messages))
                return redirect('operation_detail', pk=operation.pk)

            messages.success(
                request,
                "Opération modifiée." if change else "Rien n'a changé."
            )

            return redirect('operation_detail', pk=operation.pk)

    else:

        form = form_class(instance=operation)

    return render(
        request,
        'finance/operations/update_form.html',
        {
            'form': form,
            'operation': operation,
        }
    )


@finance_requise
@require_POST
def operation_annuler(request, pk):
    """Annuler une opération fausse : elle reste visible, barrée, et ne compte plus."""

    operation = get_object_or_404(Operation, pk=pk)

    try:
        annuler_operation(
            operation=operation, utilisateur=request.user,
            motif=request.POST.get('motif', ''),
        )
        messages.success(request, "Opération annulée.")
    except ValidationError as erreur:
        messages.error(request, ' '.join(erreur.messages))

    return redirect('operation_detail', pk=operation.pk)


@finance_requise
def product_list(request):

    products = Produit.objects.select_related(
        'operation_stock',
        'operation_stock__categorie'
    ).order_by('-created_at')
    
    context = {
        'products': products
    }

    return render(
        request,
        'finance/products/list.html',
        context
    )

@finance_requise
def product_detail(request, pk):

    product = get_object_or_404(
        Produit.objects.select_related(
            'operation_stock'
        ),
        pk=pk
    )

    context = {
        'product': product,
        'contributions': (
            product.contributions
            .select_related('agent')
            .all()
            .order_by('-quantite_attachee')
        )
    }

    return render(
        request,
        'finance/products/detail.html',
        context
    )

@finance_requise
def product_update(request, pk):
    product = get_object_or_404(
        Produit,
        pk=pk
    )
    if request.method == 'POST':
        form = ProduitForm(
            request.POST,
            instance=product
        )
        if form.is_valid():
            form.save()
            return redirect(
                'product_detail',
                pk=product.pk
            )
    else:
        form = ProduitForm(
            instance=product
        )
    context = {
        'form': form,
        'product': product,
    }

    return render(
        request,
        'finance/products/form.html',
        context
    )

@finance_requise
def production_create(request, produit_id):
    produit = get_object_or_404(
        Produit,
        pk=produit_id
    )
    if request.method == 'POST':
        form = ProductionAgentForm(
            request.POST,
            superviseur=request.user
        )
        if form.is_valid():
            production = form.save(
                commit=False
            )
            production.produit = produit
            production.save()
            messages.success(
                request,
                "Production enregistrée."
            )
            return redirect(
                'product_list'
            )
    else:
        form = ProductionAgentForm(
            superviseur=request.user
        )
    return render(
        request,
        'finance/products/production/form.html',
        {
            'form': form,
            'produit': produit
        }
    )

@finance_requise
def production_update(request, pk):

    production = get_object_or_404(
        ProductionAgent,
        pk=pk
    )
    if request.method == 'POST':

        form = ProductionAgentForm(
            request.POST,
            instance=production,
            superviseur=request.user
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Production modifiée avec succès."
            )

            return redirect(
                'product_detail',
                pk=production.produit.pk
            )

    else:

        form = ProductionAgentForm(
            instance=production,
            superviseur=request.user
        )

    return render(
        request,
        'finance/products/production/form.html',
        {
            'form': form,
            'produit': production.produit,
            'is_update': True
        }
    )