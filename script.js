
// Welcome message in browser console
console.log("Welcome to CraftConnect!");

// Confirm before placing an order
document.addEventListener("DOMContentLoaded", function () {

    const orderForm = document.querySelector(
        'form[action="/checkout"]'
    );

    if (orderForm) {

        orderForm.addEventListener("submit", function(event) {

            const address = document.querySelector(
                'textarea[name="address"]'
            );

            if (!address || address.value.trim().length < 5) {
                event.preventDefault();
                alert("Please enter a valid delivery address.");
                return;
            }

            const confirmOrder = confirm(
                "Are you sure you want to place your order?"
            );

            if (!confirmOrder) {
                event.preventDefault();
            }
        });
    }

});
