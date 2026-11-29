(function () {
    const locationButton = document.getElementById("use-my-location");
    const locationStatus = document.getElementById("location-status");
    const latitudeInput = document.getElementById("id_latitude");
    const longitudeInput = document.getElementById("id_longitude");
    const addressInput = document.getElementById("id_address");

    if (!locationButton || !latitudeInput || !longitudeInput || !addressInput) {
        return;
    }

    function setStatus(message, isError) {
        locationStatus.textContent = message;
        locationStatus.classList.toggle("text-danger", Boolean(isError));
        locationStatus.classList.toggle("text-muted", !isError);
    }

    locationButton.addEventListener("click", function () {
        if (!navigator.geolocation) {
            setStatus("Location services are not supported by this browser.", true);
            return;
        }

        setStatus("Requesting location permission...");
        locationButton.disabled = true;

        navigator.geolocation.getCurrentPosition(
            async function (position) {
                const latitude = position.coords.latitude;
                const longitude = position.coords.longitude;

                latitudeInput.value = latitude.toFixed(6);
                longitudeInput.value = longitude.toFixed(6);
                setStatus("Location found. Getting the address...");

                try {
                    const params = new URLSearchParams({
                        lat: latitude.toString(),
                        lon: longitude.toString()
                    });
                    const reverseGeocodeUrl =
                        locationButton.dataset.reverseGeocodeUrl;
                    const response = await fetch(
                        `${reverseGeocodeUrl}?${params.toString()}`,
                        { headers: { "Accept": "application/json" } }
                    );
                    const data = await response.json();

                    if (!response.ok) {
                        throw new Error(data.error || "Address lookup failed.");
                    }

                    addressInput.value = data.address;
                    setStatus("Location and address filled.");
                } catch (error) {
                    setStatus(
                        "Coordinates filled, but the address could not be retrieved.",
                        true
                    );
                } finally {
                    locationButton.disabled = false;
                }
            },
            function (error) {
                let message = "Location permission was denied or unavailable.";

                if (error.code === error.PERMISSION_DENIED) {
                    message = "Location permission was denied. You can enter the address manually.";
                } else if (error.code === error.POSITION_UNAVAILABLE) {
                    message = "Your location is currently unavailable.";
                } else if (error.code === error.TIMEOUT) {
                    message = "Location request timed out. Please try again.";
                }

                setStatus(message, true);
                locationButton.disabled = false;
            },
            {
                enableHighAccuracy: true,
                timeout: 15000,
                maximumAge: 60000
            }
        );
    });
})();
