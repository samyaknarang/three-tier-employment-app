const form = document.getElementById("employee-form");
const employeeContainer = document.getElementById("employees");
const message = document.getElementById("message");

const API_URL = "/api/employees";


async function loadEmployees() {
    try {
        const response = await fetch(API_URL);

        if (!response.ok) {
            throw new Error("Unable to retrieve employees");
        }

        const employees = await response.json();

        employeeContainer.replaceChildren();

        employees.forEach(employee => {
            const card = document.createElement("div");
            card.className = "employee-card";

            const details = document.createElement("div");

            const heading = document.createElement("h3");
            heading.textContent = employee.name;

            const role = document.createElement("p");
            role.textContent = employee.role;

            const department = document.createElement("p");
            department.textContent = employee.department;

            details.append(heading, role, department);

            const actions = document.createElement("div");
            actions.className = "actions";

            const editButton = document.createElement("button");
            editButton.textContent = "Edit";
            editButton.addEventListener("click", () => editEmployee(employee));

            const deleteButton = document.createElement("button");
            deleteButton.textContent = "Delete";
            deleteButton.className = "delete-btn";
            deleteButton.addEventListener("click", () => deleteEmployee(employee.id));

            actions.append(editButton, deleteButton);
            card.append(details, actions);

            employeeContainer.appendChild(card);
        });

        if (employees.length === 0) {
            employeeContainer.textContent = "No employees found.";
        }

    } catch (error) {
        message.textContent = error.message;
    }
}


// CREATE EMPLOYEE
form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const employee = {
        name: document.getElementById("name").value,
        role: document.getElementById("role").value,
        department: document.getElementById("department").value
    };

    try {
        const response = await fetch(API_URL, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(employee)
        });

        if (!response.ok) {
            throw new Error("Unable to add employee");
        }

        form.reset();
        message.textContent = "";
        await loadEmployees();

    } catch (error) {
        message.textContent = error.message;
    }
});


// UPDATE EMPLOYEE
async function editEmployee(employee) {
    const name = prompt("Employee name:", employee.name);
    if (name === null) return;

    const role = prompt("Employee role:", employee.role);
    if (role === null) return;

    const department = prompt("Department:", employee.department);
    if (department === null) return;

    try {
        const response = await fetch(`${API_URL}/${employee.id}`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name, role, department })
        });

        if (!response.ok) {
            throw new Error("Unable to update employee");
        }

        await loadEmployees();

    } catch (error) {
        message.textContent = error.message;
    }
}


// DELETE EMPLOYEE
async function deleteEmployee(id) {
    if (!confirm("Are you sure you want to delete this employee?")) {
        return;
    }

    try {
        const response = await fetch(`${API_URL}/${id}`, {
            method: "DELETE"
        });

        if (!response.ok) {
            throw new Error("Unable to delete employee");
        }

        await loadEmployees();

    } catch (error) {
        message.textContent = error.message;
    }
}


// Load employees when page opens
loadEmployees();