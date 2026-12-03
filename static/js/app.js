// Client-side validation for the camper, activity, and expense forms.
// This gives instant feedback; the server validates again (never trust the browser alone).

const errorBox = document.getElementById("form-errors");
const emailPattern = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

// Read and trim the value of a form field by its id.
const value = (id) => document.getElementById(id).value.trim();

function showErrors(errors) {
    if (!errorBox) return;
    errorBox.replaceChildren();
    const list = document.createElement("ul");
    errors.forEach((message) => {
        const item = document.createElement("li");
        item.textContent = message;
        list.appendChild(item);
    });
    errorBox.appendChild(list);
    errorBox.hidden = false;
    errorBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

// Runs the validator when the form is submitted; blocks the submit if it finds errors.
function attachValidation(formId, validate) {
    const form = document.getElementById(formId);
    if (!form) return;

    form.addEventListener("submit", (event) => {
        const errors = validate();
        if (errors.length > 0) {
            event.preventDefault(); // stop the form from being sent
            showErrors(errors);
        }
    });
}

attachValidation("camper-form", () => {
    const errors = [];
    const age = Number(value("camper-age"));
    const fee = Number(value("camper-fee"));

    if (!value("camper-name")) {
        errors.push("Camper name is required.");
    }
    if (value("camper-age") === "" || !Number.isInteger(age) || age < 5 || age > 18) {
        errors.push("Age must be a whole number between 5 and 18.");
    }
    if (!emailPattern.test(value("camper-email"))) {
        errors.push("Please enter a valid guardian email address.");
    }
    if (value("camper-fee") === "" || Number.isNaN(fee) || fee < 0 || fee > 5000) {
        errors.push("Fee must be a number between $0 and $5,000.");
    }
    return errors;
});

attachValidation("activity-form", () => {
    const errors = [];
    const start = value("activity-start");
    const end = value("activity-end");

    if (!value("activity-name")) {
        errors.push("Activity name is required.");
    }
    if (!value("activity-date")) {
        errors.push("Please choose a date.");
    }
    if (!start || !end) {
        errors.push("Please enter a start and end time.");
    } else if (end <= start) {
        // "HH:MM" strings compare correctly as text.
        errors.push("End time must be after the start time.");
    }
    if (!value("activity-location")) {
        errors.push("Location is required.");
    }
    return errors;
});

attachValidation("expense-form", () => {
    const errors = [];
    const amount = Number(value("expense-amount"));

    if (!value("expense-description")) {
        errors.push("Expense description is required.");
    }
    if (value("expense-amount") === "" || Number.isNaN(amount) || amount <= 0 || amount > 100000) {
        errors.push("Amount must be greater than $0 and at most $100,000.");
    }
    if (!value("expense-date")) {
        errors.push("Please choose a date.");
    }
    return errors;
});

attachValidation("settings-form", () => {
    const errors = [];
    const location = value("settings-location");

    if (!location) {
        errors.push("Please enter a camp location.");
    } else if (location.length > 80) {
        errors.push("Location is too long.");
    } else if (!/^[\p{L}\p{N} .,'\-]+$/u.test(location)) {
        errors.push("Use only letters, numbers, spaces, commas, periods, hyphens, and apostrophes.");
    }
    return errors;
});

// ---------- Weather check and parent notice (Schedule page) ----------
// These requests go to our own Flask routes (same origin). The browser never
// contacts the weather or AI services directly, so no API keys are exposed.

async function fetchJson(url, options) {
    const response = await fetch(url, options);
    let data = {};
    try {
        data = await response.json();
    } catch (error) {
        // The server sent something that isn't JSON; fall through to the generic message.
    }
    if (!response.ok) {
        throw new Error(data.error || "Something went wrong. Please try again.");
    }
    return data;
}

document.querySelectorAll(".weather-btn").forEach((button) => {
    button.addEventListener("click", async () => {
        const id = button.dataset.activityId;
        const result = document.getElementById(`weather-${id}`);
        const noticeButton = document.querySelector(`.notice-btn[data-activity-id="${id}"]`);

        button.disabled = true;
        result.className = "weather-result";
        result.textContent = "Checking forecast...";

        try {
            const data = await fetchJson(`/api/weather/${id}`);
            result.textContent = data.note;
            result.className = `weather-result risk-${data.risk.level}`;
            noticeButton.hidden = false;
        } catch (error) {
            result.textContent = error.message;
            result.className = "weather-result risk-error";
        } finally {
            button.disabled = false;
        }
    });
});

const noticeCard = document.getElementById("notice-card");
const noticeText = document.getElementById("notice-text");
const noticeStatus = document.getElementById("notice-status");

document.querySelectorAll(".notice-btn").forEach((button) => {
    button.addEventListener("click", async () => {
        const id = button.dataset.activityId;
        const originalLabel = button.textContent;

        button.disabled = true;
        button.textContent = "Drafting...";

        try {
            const data = await fetchJson(`/api/notice/${id}`, { method: "POST" });
            noticeText.value = data.notice;
            noticeStatus.textContent = "Draft ready. Edit it as needed before sending.";
        } catch (error) {
            noticeText.value = "";
            noticeStatus.textContent = error.message;
        } finally {
            button.disabled = false;
            button.textContent = originalLabel;
            noticeCard.hidden = false;
            noticeCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
        }
    });
});

const copyButton = document.getElementById("copy-notice");
if (copyButton) {
    copyButton.addEventListener("click", async () => {
        try {
            await navigator.clipboard.writeText(noticeText.value);
            noticeStatus.textContent = "Copied to clipboard.";
        } catch (error) {
            noticeStatus.textContent = "Couldn't copy automatically. Select the text and copy it.";
        }
    });
}