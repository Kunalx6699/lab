interface flyable{ 
void fly_obj();
}

class UFO implements flyable{
public void fly_obj(){ 
System.out.println("UFO flying");
}
}
class Airplane implements flyable{
public void fly_obj(){ 
System.out.println("Airplane flying");
}
}

class Private_Jet implements flyable{ 
public void fly_obj(){ 
System.out.println("Private Jet flying");
}
}

public class main{
public static void main (String[] args){ 
UFO space = new UFO(); 
space.fly_obj();
Airplane air = new Airplane();
air.fly_obj();
Private_Jet jet = new Private_Jet();
jet.fly_obj();
}
}
