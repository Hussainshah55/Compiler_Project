// MiniLang example: variable declarations and I/O
int age = 25;
float salary = 5000.50;
string name = "Ali";
bool active = true;

const int MAX = 100;

func greet(string person)
{
    print("Hello");
    print(person);
}

if (age >= 18)
{
    print("Adult");
}
else
{
    print("Minor");
}

int count = 0;
while (count < 5)
{
    count = count + 1;
}
