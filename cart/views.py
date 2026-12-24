from django.shortcuts import render
from django.shortcuts import get_object_or_404, redirect
from movies.models import Movie
from .models import Order, Item, Feedback
from django.contrib.auth.decorators import login_required
from .utils import calculate_cart_total
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

def index(request):
    cart_total = 0
    movies_in_cart = []
    cart = request.session.get('cart', {})
    movie_ids = list(cart.keys())
    if (movie_ids != []):
        movies_in_cart = Movie.objects.filter(id__in=movie_ids)
        cart_total = calculate_cart_total(cart, movies_in_cart)
    template_data = {}
    template_data['title'] = 'Cart'
    template_data['movies_in_cart'] = movies_in_cart
    template_data['cart_total'] = cart_total
    return render(request, 'cart/index.html', {'template_data': template_data})


def add(request, id):
    get_object_or_404(Movie, id=id)
    cart = request.session.get('cart', {})
    cart[id] = request.POST['quantity']
    request.session['cart'] = cart
    return redirect('cart.index')


def clear(request):
    request.session['cart'] = {}
    return redirect('cart.index')


@login_required
def purchase(request):
    # Only the button on the cart page can place an order, not a plain link.
    if request.method != 'POST':
        return redirect('cart.index')
    cart = request.session.get('cart', {})
    movie_ids = list(cart.keys())
    if (movie_ids == []):
        return redirect('cart.index')
    movies_in_cart = Movie.objects.filter(id__in=movie_ids)
    cart_total = calculate_cart_total(cart, movies_in_cart)
    order = Order()
    order.user = request.user
    order.total = cart_total
    order.save()
    for movie in movies_in_cart:
        item = Item()
        item.movie = movie
        item.price = movie.price
        item.order = order
        item.quantity = cart[str(movie.id)]
        item.save()
    request.session['cart'] = {}
    template_data = {}
    template_data['title'] = 'Purchase confirmation'
    template_data['order_id'] = order.id
    # Set flag to show feedback modal
    template_data['show_feedback_modal'] = True
    return render(request, 'cart/purchase.html',
        {'template_data': template_data})


@login_required
def submit_feedback(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            order_id = data.get('order_id')
            user_name = data.get('user_name', '').strip()
            feedback_text = data.get('feedback_text', '').strip()

            if not order_id or not feedback_text:
                return JsonResponse({'success': False, 'error': 'Missing required fields'})

            order = Order.objects.get(id=order_id, user=request.user)

            # Create feedback
            feedback = Feedback.objects.create(
                order=order,
                user_name=user_name if user_name else None,
                feedback_text=feedback_text
            )

            return JsonResponse({'success': True})
        except Order.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Order not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})

    return JsonResponse({'success': False, 'error': 'Invalid request method'})

def feedback(request):
    template_data = {}
    template_data['title'] = 'Customer Feedback'
    template_data['feedbacks'] = Feedback.objects.all().order_by('-created_at')
    return render(request, 'cart/feedback.html', {'template_data': template_data})


